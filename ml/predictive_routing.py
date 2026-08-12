"""
ResQRoute AI - Arrival-Time-Aware Predictive A* Router
------------------------------------------------------
Core algorithm for ResQRoute AI: time-dependent A* search that computes edge traversal
costs dynamically using XGBoost predictions evaluated at the projected future segment entry time.
"""

import os
import sys
import heapq
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List, Tuple, Union, Optional
import numpy as np
import networkx as nx

# Ensure project root is in sys.path
root_path = Path(__file__).resolve().parent.parent
if str(root_path) not in sys.path:
    sys.path.insert(0, str(root_path))

from ml.predict_service import predict_travel_time
from ml.road_network import RoadNetworkManager


class PredictiveAStarRouter:
    """
    Time-Dependent Predictive A* Router for Emergency Vehicles.
    """

    MAX_SPEED_MS = 33.33  # 120 km/h max speed for admissible heuristic scaling

    def __init__(self, graph: Optional[nx.MultiDiGraph] = None):
        self.graph = graph

    def _calculate_heuristic(self, node: Any, destination: Any, mode: str = "admissible") -> float:
        """
        Calculates heuristic estimate from node to destination.
        mode="admissible": distance_meters / max_speed_ms (guaranteed admissible)
        mode="zero": 0.0 (Dijkstra mode)
        """
        if mode == "zero" or self.graph is None:
            return 0.0

        try:
            u_node = self.graph.nodes[node]
            d_node = self.graph.nodes[destination]

            u_lat = u_node.get("y", u_node.get("lat", 0.0))
            u_lon = u_node.get("x", u_node.get("lon", 0.0))
            d_lat = d_node.get("y", d_node.get("lat", 0.0))
            d_lon = d_node.get("x", d_node.get("lon", 0.0))

            # Approximate Euclidean distance in meters
            dx = (u_lon - d_lon) * 111000.0 * np.cos(np.radians(u_lat))
            dy = (u_lat - d_lat) * 111000.0
            dist_meters = np.sqrt(dx * dx + dy * dy)

            # Heuristic in seconds: distance / max_possible_speed
            return float(dist_meters / self.MAX_SPEED_MS)
        except Exception:
            return 0.0

    def find_route(
        self,
        source: Any,
        destination: Any,
        departure_time: Union[str, datetime],
        traffic_state: Optional[Dict[str, Any]] = None,
        heuristic_mode: str = "admissible",
    ) -> Dict[str, Any]:
        """
        Computes arrival-time-aware predictive optimal route.

        Parameters:
        -----------
        source: node ID
            Origin junction node ID
        destination: node ID
            Destination hospital node ID
        departure_time: str or datetime
            Departure time (e.g. '2026-08-01T08:00:00' or datetime)
        traffic_state: dict
            Base traffic state parameters
        heuristic_mode: 'admissible' or 'zero'
        """
        if self.graph is None:
            raise ValueError("Road network graph is not initialized.")

        if source not in self.graph or destination not in self.graph:
            raise ValueError(f"Source '{source}' or Destination '{destination}' not in graph.")

        # Parse departure time
        if isinstance(departure_time, str):
            dep_dt = datetime.fromisoformat(departure_time.replace("Z", "+00:00"))
        else:
            dep_dt = departure_time

        if traffic_state is None:
            traffic_state = {}

        # Priority Queue: (f_score, g_score, current_node, path_nodes)
        start_h = self._calculate_heuristic(source, destination, mode=heuristic_mode)
        pq = [(start_h, 0.0, source, [source])]

        g_scores: Dict[Any, float] = {source: 0.0}
        came_from: Dict[Any, Tuple[Any, Dict[str, Any], float]] = {}

        visited = set()

        while pq:
            f_curr, g_curr, u, path = heapq.heappop(pq)

            if u == destination:
                # Target reached!
                return self._reconstruct_route_result(
                    destination=destination,
                    g_scores=g_scores,
                    came_from=came_from,
                    dep_dt=dep_dt,
                )

            if u in visited:
                continue
            visited.add(u)

            # Explore neighbors
            neighbors = self.graph[u]
            for v in neighbors:
                # Handle MultiDiGraph edge selection (choose primary key 0 or edge with min base travel time)
                edge_dict = neighbors[v]
                k = list(edge_dict.keys())[0]
                edge_data = edge_dict[k]

                segment_id = edge_data.get("segment_id", f"SEG_{u}_{v}_{k}")
                road_length = float(edge_data.get("length", edge_data.get("road_length", 1000.0)))
                road_type = edge_data.get("road_type", "Primary")
                speed_info = float(edge_data.get("speed_info", 40.0))

                # Step 1 & 2: Calculate expected entry timestamp progressive from known departure time
                entry_dt = dep_dt + timedelta(seconds=g_curr)
                entry_iso = entry_dt.isoformat()

                # Step 3 & 4: Query XGBoost for predicted edge travel time at entry timestamp
                edge_traffic_state = {
                    "current_speed": traffic_state.get("current_speed", speed_info),
                    "recent_average_speed": traffic_state.get("recent_average_speed", speed_info * 0.9),
                    "traffic_flow": traffic_state.get("traffic_flow", 25),
                    "traffic_density": traffic_state.get("traffic_density", 15),
                    "road_length": road_length,
                    "road_type": road_type,
                    "prediction_horizon": max(1, int(g_curr / 60.0)),
                }

                try:
                    predicted_travel_time_sec = predict_travel_time(
                        segment_id=segment_id,
                        target_time=entry_iso,
                        traffic_state=edge_traffic_state,
                    )
                except Exception:
                    # Fallback to base travel time if ML model uninitialized
                    speed_ms = (speed_info * 1000.0) / 3600.0
                    predicted_travel_time_sec = road_length / speed_ms

                # Step 5 & 6: Update cost and expected arrival time
                tentative_g = g_curr + predicted_travel_time_sec

                if v not in g_scores or tentative_g < g_scores[v]:
                    g_scores[v] = tentative_g
                    h_val = self._calculate_heuristic(v, destination, mode=heuristic_mode)
                    f_val = tentative_g + h_val

                    came_from[v] = (u, {
                        "segment_id": segment_id,
                        "road_length": road_length,
                        "road_type": road_type,
                        "speed_info": speed_info,
                        "entry_time": entry_iso,
                        "arrival_time": (entry_dt + timedelta(seconds=predicted_travel_time_sec)).isoformat(),
                        "predicted_travel_time_seconds": round(predicted_travel_time_sec, 2),
                    }, predicted_travel_time_sec)

                    heapq.heappush(pq, (f_val, tentative_g, v, path + [v]))

        # Path not found
        raise ValueError(f"No valid route found between node '{source}' and '{destination}'.")

    def _reconstruct_route_result(
        self,
        destination: Any,
        g_scores: Dict[Any, float],
        came_from: Dict[Any, Tuple[Any, Dict[str, Any], float]],
        dep_dt: datetime,
    ) -> Dict[str, Any]:
        """Reconstructs selected route, total metrics, and segment breakdown."""
        total_time_sec = g_scores[destination]
        eta_dt = dep_dt + timedelta(seconds=total_time_sec)

        # Backtrack path
        curr = destination
        path_nodes = [curr]
        segments_reversed = []
        total_distance = 0.0

        while curr in came_from:
            prev, seg_info, cost = came_from[curr]
            path_nodes.append(prev)
            segments_reversed.append(seg_info)
            total_distance += seg_info["road_length"]
            curr = prev

        path_nodes.reverse()
        segments_reversed.reverse()

        return {
            "selected_route": path_nodes,
            "predicted_eta": eta_dt.isoformat(),
            "predicted_total_travel_time_seconds": round(total_time_sec, 2),
            "predicted_total_travel_time_minutes": round(total_time_sec / 60.0, 2),
            "total_distance_meters": round(total_distance, 2),
            "departure_time": dep_dt.isoformat(),
            "segment_breakdown": segments_reversed,
        }
