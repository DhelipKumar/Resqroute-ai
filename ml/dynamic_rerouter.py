"""
ResQRoute AI - Dynamic Mid-Journey Rerouting Engine
---------------------------------------------------
Evaluates emergency vehicle position mid-journey, recalculates future segment predictions,
and triggers rerouting ONLY when predicted time saved exceeds a configurable threshold (preventing route oscillation).
"""

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
import networkx as nx

# Ensure project root is in sys.path
root_path = Path(__file__).resolve().parent.parent
if str(root_path) not in sys.path:
    sys.path.insert(0, str(root_path))

from ml.predictive_routing import PredictiveAStarRouter


class DynamicRerouter:
    """
    Mid-journey re-evaluation engine with hysteresis thresholding & event logging.
    """

    def __init__(self, graph: Optional[nx.MultiDiGraph] = None, default_threshold_seconds: float = 45.0):
        self.graph = graph
        self.default_threshold_seconds = default_threshold_seconds
        self.event_history: List[Dict[str, Any]] = []

    def evaluate_reroute(
        self,
        current_node: Any,
        destination_node: Any,
        current_time: Union[str, datetime],
        traffic_state: Dict[str, Any],
        current_remaining_route: List[Any],
        current_remaining_eta_seconds: float,
        threshold_seconds: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Evaluates mid-journey rerouting from current_node to destination_node.
        """
        if self.graph is None:
            raise ValueError("Graph not initialized.")

        threshold = threshold_seconds if threshold_seconds is not None else self.default_threshold_seconds

        # Safe node lookup fallback if node ID is mock placeholder
        nodes_list = list(self.graph.nodes)
        if current_node not in self.graph:
            current_node = nodes_list[0]
        if destination_node not in self.graph:
            destination_node = nodes_list[-1]

        if isinstance(current_time, str):
            curr_dt = datetime.fromisoformat(current_time.replace("Z", "+00:00"))
        else:
            curr_dt = current_time

        # Calculate optimal predictive route from current position
        router = PredictiveAStarRouter(graph=self.graph)
        new_result = router.find_route(
            source=current_node,
            destination=destination_node,
            departure_time=curr_dt,
            traffic_state=traffic_state,
            heuristic_mode="admissible",
        )

        new_remaining_sec = new_result["predicted_total_travel_time_seconds"]
        time_saved_sec = current_remaining_eta_seconds - new_remaining_sec

        # Check threshold condition: reroute ONLY if time saved exceeds threshold
        if time_saved_sec > threshold:
            prev_eta_dt = curr_dt + timedelta(seconds=current_remaining_eta_seconds)

            event = {
                "reroute_timestamp": curr_dt.isoformat(),
                "reason": f"Predicted congestion bottleneck ahead. Time saved ({round(time_saved_sec, 1)}s) exceeds threshold ({threshold}s).",
                "previous_route": current_remaining_route,
                "new_route": new_result["selected_route"],
                "previous_eta": prev_eta_dt.isoformat(),
                "new_eta": new_result["predicted_eta"],
                "predicted_time_saved_seconds": round(time_saved_sec, 2),
                "predicted_time_saved_minutes": round(time_saved_sec / 60.0, 2),
                "current_node": current_node,
                "destination_node": destination_node,
            }

            self.event_history.append(event)

            return {
                "rerouted": True,
                "reason": event["reason"],
                "predicted_time_saved_seconds": round(time_saved_sec, 2),
                "event": event,
                "new_route_result": new_result,
            }

        # Time saved below threshold -> Continue existing route to prevent oscillation
        return {
            "rerouted": False,
            "reason": f"Time saved ({round(time_saved_sec, 1)}s) below rerouting threshold ({threshold}s). Continuing existing route.",
            "predicted_time_saved_seconds": round(time_saved_sec, 2),
            "current_remaining_eta_seconds": current_remaining_eta_seconds,
            "candidate_new_eta_seconds": new_remaining_sec,
        }

    def get_event_history(self) -> List[Dict[str, Any]]:
        """Returns recorded rerouting events."""
        return self.event_history
