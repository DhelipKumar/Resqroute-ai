"""
ResQRoute AI - Routing Baselines & Comparative Evaluation Module
-----------------------------------------------------------------
Implements Strategy Pattern for:
1. Method 1: Shortest-Distance Routing (Physical length minimization)
2. Method 2: Current-Traffic Routing (Departure-time static travel time minimization)
3. Method 3: ResQRoute AI Predictive Routing (Arrival-time-aware time-dependent A*)

Provides scientific evaluation without pre-determining or forcing ResQRoute as winner.
"""

import os
import sys
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List, Tuple, Union, Optional
import networkx as nx

# Ensure project root is in sys.path
root_path = Path(__file__).resolve().parent.parent
if str(root_path) not in sys.path:
    sys.path.insert(0, str(root_path))

from ml.predictive_routing import PredictiveAStarRouter
from ml.predict_service import predict_travel_time


class BaseRoutingStrategy(ABC):
    """Abstract Base Class for Routing Strategies."""

    def __init__(self, graph: Optional[nx.MultiDiGraph] = None):
        self.graph = graph

    @abstractmethod
    def find_route(
        self,
        source: Any,
        destination: Any,
        departure_time: Union[str, datetime],
        traffic_state: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Calculates route and returns standardized result format."""
        pass

    def _format_result(
        self,
        strategy_id: str,
        strategy_name: str,
        path_nodes: List[Any],
        dep_dt: datetime,
        total_time_sec: float,
        total_dist_meters: float,
        segments: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Standardized output structure across all 3 strategies."""
        eta_dt = dep_dt + timedelta(seconds=total_time_sec)
        return {
            "strategy_id": strategy_id,
            "strategy_name": strategy_name,
            "selected_route": path_nodes,
            "departure_time": dep_dt.isoformat(),
            "predicted_eta": eta_dt.isoformat(),
            "predicted_total_travel_time_seconds": round(total_time_sec, 2),
            "predicted_total_travel_time_minutes": round(total_time_sec / 60.0, 2),
            "total_distance_meters": round(total_dist_meters, 2),
            "segment_breakdown": segments,
        }


class ShortestDistanceRouter(BaseRoutingStrategy):
    """
    Method 1: Shortest-Distance Routing.
    Calculates path that minimizes physical road length in meters.
    """

    def find_route(
        self,
        source: Any,
        destination: Any,
        departure_time: Union[str, datetime],
        traffic_state: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        if self.graph is None:
            raise ValueError("Graph not initialized.")

        if isinstance(departure_time, str):
            dep_dt = datetime.fromisoformat(departure_time.replace("Z", "+00:00"))
        else:
            dep_dt = departure_time

        # Find shortest physical path by edge length
        path_nodes = nx.shortest_path(self.graph, source=source, target=destination, weight="length")

        # Evaluate journey duration along this static path progressively
        total_time_sec = 0.0
        total_dist_meters = 0.0
        segments = []
        curr_dt = dep_dt

        for i in range(len(path_nodes) - 1):
            u, v = path_nodes[i], path_nodes[i + 1]
            edge_dict = self.graph[u][v]
            k = list(edge_dict.keys())[0]
            data = edge_dict[k]

            seg_id = data.get("segment_id", f"SEG_{u}_{v}_{k}")
            road_length = float(data.get("length", data.get("road_length", 1000.0)))
            speed_info = float(data.get("speed_info", 40.0))
            road_type = data.get("road_type", "Primary")

            # Progressive evaluation at entry time
            entry_iso = curr_dt.isoformat()
            edge_traffic_state = {
                "current_speed": traffic_state.get("current_speed", speed_info) if traffic_state else speed_info,
                "recent_average_speed": speed_info * 0.9,
                "traffic_flow": 25,
                "traffic_density": 15,
                "road_length": road_length,
                "road_type": road_type,
                "prediction_horizon": max(1, int(total_time_sec / 60.0)),
            }

            try:
                seg_time_sec = predict_travel_time(seg_id, entry_iso, edge_traffic_state)
            except Exception:
                speed_ms = (speed_info * 1000.0) / 3600.0
                seg_time_sec = road_length / speed_ms

            arr_dt = curr_dt + timedelta(seconds=seg_time_sec)
            segments.append({
                "segment_id": seg_id,
                "source": u,
                "destination": v,
                "road_length": road_length,
                "road_type": road_type,
                "entry_time": entry_iso,
                "arrival_time": arr_dt.isoformat(),
                "predicted_travel_time_seconds": round(seg_time_sec, 2),
            })

            total_time_sec += seg_time_sec
            total_dist_meters += road_length
            curr_dt = arr_dt

        return self._format_result(
            strategy_id="shortest_distance",
            strategy_name="Shortest Distance Routing (Dijkstra)",
            path_nodes=path_nodes,
            dep_dt=dep_dt,
            total_time_sec=total_time_sec,
            total_dist_meters=total_dist_meters,
            segments=segments,
        )


class CurrentTrafficRouter(BaseRoutingStrategy):
    """
    Method 2: Current-Traffic Routing.
    Calculates path that minimizes travel time evaluated statically at departure time T0.
    """

    def find_route(
        self,
        source: Any,
        destination: Any,
        departure_time: Union[str, datetime],
        traffic_state: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        if self.graph is None:
            raise ValueError("Graph not initialized.")

        if isinstance(departure_time, str):
            dep_dt = datetime.fromisoformat(departure_time.replace("Z", "+00:00"))
        else:
            dep_dt = departure_time

        # Find shortest travel time path using static departure-time edge weights (base_travel_time)
        path_nodes = nx.shortest_path(self.graph, source=source, target=destination, weight="base_travel_time")

        # Evaluate journey duration along this path as vehicle moves forward
        total_time_sec = 0.0
        total_dist_meters = 0.0
        segments = []
        curr_dt = dep_dt

        for i in range(len(path_nodes) - 1):
            u, v = path_nodes[i], path_nodes[i + 1]
            edge_dict = self.graph[u][v]
            k = list(edge_dict.keys())[0]
            data = edge_dict[k]

            seg_id = data.get("segment_id", f"SEG_{u}_{v}_{k}")
            road_length = float(data.get("length", data.get("road_length", 1000.0)))
            speed_info = float(data.get("speed_info", 40.0))
            road_type = data.get("road_type", "Primary")

            entry_iso = curr_dt.isoformat()
            edge_traffic_state = {
                "current_speed": traffic_state.get("current_speed", speed_info) if traffic_state else speed_info,
                "recent_average_speed": speed_info * 0.9,
                "traffic_flow": 25,
                "traffic_density": 15,
                "road_length": road_length,
                "road_type": road_type,
                "prediction_horizon": max(1, int(total_time_sec / 60.0)),
            }

            try:
                seg_time_sec = predict_travel_time(seg_id, entry_iso, edge_traffic_state)
            except Exception:
                speed_ms = (speed_info * 1000.0) / 3600.0
                seg_time_sec = road_length / speed_ms

            arr_dt = curr_dt + timedelta(seconds=seg_time_sec)
            segments.append({
                "segment_id": seg_id,
                "source": u,
                "destination": v,
                "road_length": road_length,
                "road_type": road_type,
                "entry_time": entry_iso,
                "arrival_time": arr_dt.isoformat(),
                "predicted_travel_time_seconds": round(seg_time_sec, 2),
            })

            total_time_sec += seg_time_sec
            total_dist_meters += road_length
            curr_dt = arr_dt

        return self._format_result(
            strategy_id="current_traffic",
            strategy_name="Current Traffic Routing (Departure-Time Static)",
            path_nodes=path_nodes,
            dep_dt=dep_dt,
            total_time_sec=total_time_sec,
            total_dist_meters=total_dist_meters,
            segments=segments,
        )


class PredictiveResQRouteRouter(BaseRoutingStrategy):
    """
    Method 3: ResQRoute AI Arrival-Time-Aware Predictive Routing.
    Wraps PredictiveAStarRouter.
    """

    def find_route(
        self,
        source: Any,
        destination: Any,
        departure_time: Union[str, datetime],
        traffic_state: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        router = PredictiveAStarRouter(graph=self.graph)
        result = router.find_route(
            source=source,
            destination=destination,
            departure_time=departure_time,
            traffic_state=traffic_state,
            heuristic_mode="admissible",
        )
        return {
            "strategy_id": "predictive_resqroute",
            "strategy_name": "ResQRoute AI (Arrival-Time-Aware Predictive A*)",
            **result,
        }


class RouteComparator:
    """
    Executes all three routing strategies under identical inputs and produces an unbiased scientific comparison.
    """

    def __init__(self, graph: nx.MultiDiGraph):
        self.graph = graph
        self.strategies = [
            ShortestDistanceRouter(graph),
            CurrentTrafficRouter(graph),
            PredictiveResQRouteRouter(graph),
        ]

    def compare_all(
        self,
        source: Any,
        destination: Any,
        departure_time: Union[str, datetime],
        traffic_state: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Executes all 3 methods and evaluates empirical performance.
        """
        results = []
        for strategy in self.strategies:
            res = strategy.find_route(source, destination, departure_time, traffic_state)
            results.append(res)

        # Identify empirical winner strictly based on minimum travel duration
        sorted_results = sorted(results, key=lambda r: r["predicted_total_travel_time_seconds"])
        winner = sorted_results[0]

        shortest_res = next(r for r in results if r["strategy_id"] == "shortest_distance")
        current_res = next(r for r in results if r["strategy_id"] == "current_traffic")
        resqroute_res = next(r for r in results if r["strategy_id"] == "predictive_resqroute")

        time_saved_vs_shortest = round(shortest_res["predicted_total_travel_time_seconds"] - resqroute_res["predicted_total_travel_time_seconds"], 2)
        time_saved_vs_current = round(current_res["predicted_total_travel_time_seconds"] - resqroute_res["predicted_total_travel_time_seconds"], 2)

        return {
            "comparison_summary": {
                "fastest_strategy_id": winner["strategy_id"],
                "fastest_strategy_name": winner["strategy_name"],
                "resqroute_time_saved_vs_shortest_seconds": time_saved_vs_shortest,
                "resqroute_time_saved_vs_current_seconds": time_saved_vs_current,
            },
            "strategies": {
                "shortest_distance": shortest_res,
                "current_traffic": current_res,
                "predictive_resqroute": resqroute_res,
            },
        }
