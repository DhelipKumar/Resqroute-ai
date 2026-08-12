import os
import sys
from pathlib import Path
import pytest
from datetime import datetime
from fastapi.testclient import TestClient

# Ensure project root is in sys.path
root_path = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_path))

from ml.road_network import RoadNetworkManager
from ml.dynamic_rerouter import DynamicRerouter
from backend.app.main import app

client = TestClient(app)


@pytest.fixture
def road_manager():
    mgr = RoadNetworkManager()
    mgr.load_osm_network()
    return mgr


def test_dynamic_reroute_threshold_filtering(road_manager):
    """Verify time savings below threshold (e.g. 0s < 45s) do NOT trigger rerouting to prevent oscillation."""
    rerouter = DynamicRerouter(graph=road_manager.graph, default_threshold_seconds=45.0)
    nodes = list(road_manager.graph.nodes)
    src_node, dst_node = nodes[0], nodes[-1]

    # Calculate actual path ETA first to establish realistic benchmark
    from ml.predictive_routing import PredictiveAStarRouter
    router = PredictiveAStarRouter(graph=road_manager.graph)
    base_res = router.find_route(src_node, dst_node, "2026-08-01T08:05:00", {})
    actual_eta_sec = base_res["predicted_total_travel_time_seconds"]

    res = rerouter.evaluate_reroute(
        current_node=src_node,
        destination_node=dst_node,
        current_time="2026-08-01T08:05:00",
        traffic_state={"scenario": "normal_traffic"},
        current_remaining_route=[src_node, dst_node],
        current_remaining_eta_seconds=actual_eta_sec,  # No time saved
        threshold_seconds=45.0,
    )

    assert res["rerouted"] is False
    assert "below" in res["reason"].lower() or "threshold" in res["reason"].lower()


def test_dynamic_reroute_major_bottleneck(road_manager):
    """Verify time savings above threshold (e.g. 300s > 45s) trigger dynamic rerouting."""
    rerouter = DynamicRerouter(graph=road_manager.graph, default_threshold_seconds=45.0)
    nodes = list(road_manager.graph.nodes)
    src_node, dst_node = nodes[0], nodes[-1]

    res = rerouter.evaluate_reroute(
        current_node=src_node,
        destination_node=dst_node,
        current_time="2026-08-01T08:05:00",
        traffic_state={"scenario": "congestion_after_departure"},
        current_remaining_route=[src_node, dst_node],
        current_remaining_eta_seconds=3000.0,  # Heavily delayed current route
        threshold_seconds=45.0,
    )

    assert res["rerouted"] is True
    assert res["predicted_time_saved_seconds"] > 45.0
    assert "event" in res
    assert res["event"]["reason"] is not None
    assert len(rerouter.get_event_history()) == 1


def test_api_dynamic_rerouting_endpoints():
    """Test POST /api/routing/reroute and GET /api/routing/reroute-events REST API."""
    payload = {
        "current_node": 101,
        "destination_node": 109,
        "current_time": "2026-08-01T08:05:00",
        "traffic_state": {"scenario": "congestion_after_departure"},
        "current_remaining_route": [101, 102, 103, 104, 109],
        "current_remaining_eta_seconds": 3000.0,
        "threshold_seconds": 45.0,
    }

    res_post = client.post("/api/routing/reroute", json=payload)
    assert res_post.status_code == 200
    data = res_post.json()
    assert data["rerouted"] is True

    res_history = client.get("/api/routing/reroute-events")
    assert res_history.status_code == 200
    history = res_history.json()
    assert len(history) >= 1
