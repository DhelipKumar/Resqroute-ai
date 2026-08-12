import os
import sys
from pathlib import Path
from datetime import datetime, timedelta
import pytest
import networkx as nx

# Ensure project root is in sys.path
root_path = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_path))

from ml.predictive_routing import PredictiveAStarRouter


@pytest.fixture
def synthetic_bottleneck_graph():
    """
    Creates a small synthetic graph with 2 alternative paths:
    Node 1 (Source) -> Node 4 (Destination)

    Path A: 1 -> 2 -> 4 (Distance: 1000m)
      - Segment 1->2 (500m): Travel time = 200s (Entry 08:00 AM, Arrival 08:03:20 AM)
      - Segment 2->4 (500m): At 08:03:20 AM, surge occurs -> travel time = 400s! Total Path A = 600s

    Path B: 1 -> 3 -> 4 (Distance: 1400m)
      - Segment 1->3 (700m): Travel time = 120s (Entry 08:00 AM, Arrival 08:02 AM)
      - Segment 3->4 (700m): Travel time = 120s (Entry 08:02 AM, Arrival 08:04 AM). Total Path B = 240s
    """
    G = nx.MultiDiGraph()
    G.add_node(1, x=80.20, y=13.08)
    G.add_node(2, x=80.22, y=13.08)
    G.add_node(3, x=80.21, y=13.07)
    G.add_node(4, x=80.24, y=13.08)

    # Path A
    G.add_edge(1, 2, key=0, segment_id="SEG_1_2", length=500.0, road_type="Primary", speed_info=50.0)
    G.add_edge(2, 4, key=0, segment_id="SEG_2_4", length=500.0, road_type="Primary", speed_info=50.0)

    # Path B
    G.add_edge(1, 3, key=0, segment_id="SEG_1_3", length=700.0, road_type="Primary", speed_info=50.0)
    G.add_edge(3, 4, key=0, segment_id="SEG_3_4", length=700.0, road_type="Primary", speed_info=50.0)

    return G


def test_predictive_router_bottleneck_bypass(synthetic_bottleneck_graph, monkeypatch):
    """
    Verifies PredictiveAStarRouter bypasses future congestion surge on Path A.
    """
    # Mock predict_travel_time to simulate future congestion surge on SEG_2_4
    def mock_predict_travel_time(segment_id, target_time, traffic_state):
        if segment_id == "SEG_2_4":
            # Heavy surge at arrival time
            return 400.0  # 400 seconds
        elif segment_id == "SEG_1_2":
            return 200.0  # 200 seconds
        elif segment_id == "SEG_1_3":
            return 120.0  # 120 seconds
        elif segment_id == "SEG_3_4":
            return 120.0  # 120 seconds
        return 150.0

    monkeypatch.setattr("ml.predictive_routing.predict_travel_time", mock_predict_travel_time)

    router = PredictiveAStarRouter(graph=synthetic_bottleneck_graph)
    result = router.find_route(
        source=1,
        destination=4,
        departure_time="2026-08-01T08:00:00",
        heuristic_mode="admissible",
    )

    # Verification: Must select Path B (1 -> 3 -> 4) to avoid 400s surge on Path A!
    assert result["selected_route"] == [1, 3, 4]
    assert result["predicted_total_travel_time_seconds"] == 240.0
    assert len(result["segment_breakdown"]) == 2


def test_route_output_structure(synthetic_bottleneck_graph, monkeypatch):
    """Verify completeness of route output schema."""
    monkeypatch.setattr("ml.predictive_routing.predict_travel_time", lambda s, t, tr: 100.0)

    router = PredictiveAStarRouter(graph=synthetic_bottleneck_graph)
    result = router.find_route(
        source=1,
        destination=4,
        departure_time="2026-08-01T08:00:00",
    )

    required_keys = [
        "selected_route",
        "predicted_eta",
        "predicted_total_travel_time_seconds",
        "predicted_total_travel_time_minutes",
        "total_distance_meters",
        "departure_time",
        "segment_breakdown",
    ]
    for key in required_keys:
        assert key in result, f"Missing key '{key}' in route result!"

    for seg in result["segment_breakdown"]:
        assert "segment_id" in seg
        assert "entry_time" in seg
        assert "arrival_time" in seg
        assert "predicted_travel_time_seconds" in seg


def test_heuristic_modes_equivalence(synthetic_bottleneck_graph, monkeypatch):
    """Verify admissible and zero (Dijkstra) heuristics produce consistent routes."""
    monkeypatch.setattr("ml.predictive_routing.predict_travel_time", lambda s, t, tr: 100.0)

    router = PredictiveAStarRouter(graph=synthetic_bottleneck_graph)
    res_admissible = router.find_route(1, 4, "2026-08-01T08:00:00", heuristic_mode="admissible")
    res_zero = router.find_route(1, 4, "2026-08-01T08:00:00", heuristic_mode="zero")

    assert res_admissible["selected_route"] == res_zero["selected_route"]
    assert res_admissible["predicted_total_travel_time_seconds"] == res_zero["predicted_total_travel_time_seconds"]
