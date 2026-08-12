import os
import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

# Ensure project root is in sys.path
root_path = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_path))

from backend.app.main import app

client = TestClient(app)


def test_endpoint_status():
    """1. Test GET /api/status"""
    res = client.get("/api/status")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["service"] == "ResQRoute AI System API"
    assert "graph_loaded" in data
    assert "ml_model_loaded" in data


def test_endpoint_traffic():
    """2. Test GET /api/traffic"""
    res = client.get("/api/traffic")
    assert res.status_code == 200
    data = res.json()
    assert "total_segments" in data
    assert "segments" in data


def test_endpoint_route():
    """3. Test POST /api/route"""
    payload = {
        "source_lat": 13.0850,
        "source_lon": 80.2100,
        "dest_lat": 13.0800,
        "dest_lon": 80.2780,
        "departure_time": "2026-08-01T08:00:00",
        "emergency_vehicle_type": "Ambulance",
    }
    res = client.post("/api/route", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "route_coordinates" in data
    assert "predicted_eta" in data
    assert "distance_meters" in data
    assert "segment_predictions" in data
    assert "expected_segment_arrival_times" in data
    assert "traffic_information" in data


def test_endpoint_route_invalid_coords():
    """Test POST /api/route input validation failure (422 Unprocessable Entity)."""
    payload = {
        "source_lat": 999.0,  # Invalid latitude (>90)
        "source_lon": 80.2100,
        "dest_lat": 13.0800,
        "dest_lon": 80.2780,
    }
    res = client.post("/api/route", json=payload)
    assert res.status_code == 422


def test_endpoint_predict():
    """4. Test POST /api/predict"""
    payload = {
        "segment_id": "SEG_101",
        "target_time": "2026-08-01T08:15:00",
        "traffic_state": {
            "current_speed": 40.0,
            "recent_average_speed": 38.0,
            "traffic_flow": 25,
            "traffic_density": 15,
            "road_length": 1200.0,
            "road_type": "Primary",
            "prediction_horizon": 10,
        },
    }
    res = client.post("/api/predict", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert data["segment_id"] == "SEG_101"
    assert data["predicted_travel_time_seconds"] > 0


def test_endpoint_simulation_controls():
    """5, 6, 7, 8. Test SUMO simulation start, pause, reset, and status endpoints."""
    # 5. Start
    res_start = client.post("/api/simulation/start", json={"scenario_name": "congestion_after_departure"})
    assert res_start.status_code == 200
    assert res_start.json()["is_running"] is True

    # 8. Status
    res_status = client.get("/api/simulation/status")
    assert res_status.status_code == 200
    assert res_status.json()["is_running"] is True

    # 6. Pause
    res_pause = client.post("/api/simulation/pause")
    assert res_pause.status_code == 200
    assert res_pause.json()["is_paused"] is True

    # 7. Reset
    res_reset = client.post("/api/simulation/reset")
    assert res_reset.status_code == 200
    assert res_reset.json()["current_step"] == 0


def test_endpoint_model_metrics():
    """9. Test GET /api/model/metrics"""
    res = client.get("/api/model/metrics")
    assert res.status_code == 200
    data = res.json()
    assert "metrics" in data
    assert "mae_seconds" in data["metrics"]
    assert "rmse_seconds" in data["metrics"]
    assert "r2_score" in data["metrics"]


def test_endpoint_results_comparison():
    """10. Test GET /api/results/comparison"""
    res = client.get("/api/results/comparison?source_lat=13.0850&source_lon=80.2100&dest_lat=13.0800&dest_lon=80.2780")
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert "comparison_summary" in data
    assert "strategies" in data
