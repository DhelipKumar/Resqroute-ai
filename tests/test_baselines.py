import os
import sys
from pathlib import Path
import pytest
import networkx as nx

# Ensure project root is in sys.path
root_path = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_path))

from ml.baselines import (
    ShortestDistanceRouter,
    CurrentTrafficRouter,
    PredictiveResQRouteRouter,
    RouteComparator,
)


@pytest.fixture
def baseline_test_graph():
    """
    Creates a simple synthetic 4-node diamond graph for baseline comparison tests.
    Node 1 (Source) -> Node 4 (Destination) via Node 2 or Node 3.
    """
    G = nx.MultiDiGraph()
    G.add_node(1, x=80.20, y=13.08)
    G.add_node(2, x=80.22, y=13.08)
    G.add_node(3, x=80.21, y=13.07)
    G.add_node(4, x=80.24, y=13.08)

    # Edge attributes
    G.add_edge(1, 2, key=0, segment_id="SEG_1_2", length=500.0, road_type="Primary", speed_info=50.0, base_travel_time=36.0)
    G.add_edge(2, 4, key=0, segment_id="SEG_2_4", length=500.0, road_type="Primary", speed_info=50.0, base_travel_time=36.0)

    G.add_edge(1, 3, key=0, segment_id="SEG_1_3", length=700.0, road_type="Primary", speed_info=50.0, base_travel_time=50.4)
    G.add_edge(3, 4, key=0, segment_id="SEG_3_4", length=700.0, road_type="Primary", speed_info=50.0, base_travel_time=50.4)

    return G


def test_standardized_output_schema_all_methods(baseline_test_graph, monkeypatch):
    """Verify all 3 routing strategies produce identical standardized output schema fields."""
    monkeypatch.setattr("ml.baselines.predict_travel_time", lambda s, t, tr: 100.0)
    monkeypatch.setattr("ml.predictive_routing.predict_travel_time", lambda s, t, tr: 100.0)

    strategies = [
        ShortestDistanceRouter(baseline_test_graph),
        CurrentTrafficRouter(baseline_test_graph),
        PredictiveResQRouteRouter(baseline_test_graph),
    ]

    expected_keys = [
        "strategy_id",
        "strategy_name",
        "selected_route",
        "departure_time",
        "predicted_eta",
        "predicted_total_travel_time_seconds",
        "predicted_total_travel_time_minutes",
        "total_distance_meters",
        "segment_breakdown",
    ]

    for strat in strategies:
        res = strat.find_route(1, 4, "2026-08-01T08:00:00")
        for key in expected_keys:
            assert key in res, f"Strategy '{strat.__class__.__name__}' output missing required key '{key}'!"

        assert isinstance(res["selected_route"], list)
        assert res["total_distance_meters"] > 0
        assert res["predicted_total_travel_time_seconds"] > 0


def test_route_comparator_unbiased_evaluation(baseline_test_graph, monkeypatch):
    """Verify RouteComparator evaluates all 3 methods and computes empirical time savings."""
    def mock_predict_travel_time(segment_id, target_time, traffic_state):
        if segment_id == "SEG_2_4":
            return 300.0  # Future congestion surge on Path A
        return 50.0

    monkeypatch.setattr("ml.baselines.predict_travel_time", mock_predict_travel_time)
    monkeypatch.setattr("ml.predictive_routing.predict_travel_time", mock_predict_travel_time)

    comparator = RouteComparator(baseline_test_graph)
    comp_result = comparator.compare_all(1, 4, "2026-08-01T08:00:00")

    assert "comparison_summary" in comp_result
    summary = comp_result["comparison_summary"]

    assert "fastest_strategy_id" in summary
    assert "resqroute_time_saved_vs_shortest_seconds" in summary
    assert "resqroute_time_saved_vs_current_seconds" in summary

    strategies = comp_result["strategies"]
    assert "shortest_distance" in strategies
    assert "current_traffic" in strategies
    assert "predictive_resqroute" in strategies
