import pytest
from fastapi.testclient import TestClient
from backend.app.main import app
from backend.app.services.traffic_provider import real_traffic_provider

client = TestClient(app)

def test_traffic_provider_caching():
    speeds1 = real_traffic_provider.get_corridor_speeds()
    assert len(speeds1) > 0
    
    speed_seg = real_traffic_provider.get_segment_speed("SEG_101")
    assert speed_seg > 0.0

def test_update_vehicle_location_endpoint():
    payload = {
        "latitude": 13.0850,
        "longitude": 80.2100,
        "timestamp": "2026-08-01T08:02:00",
        "speed": 45.0,
        "heading": 90.0,
        "accuracy": 5.0,
        "stage": 1,
        "target_destination": {"lat": 13.0878, "lon": 80.2185}
    }

    response = client.post("/api/vehicle/location", json=payload)
    assert response.status_code == 200, f"Response text: {response.text}"

    data = response.json()
    assert data["success"] is True
    assert "matched_node" in data
    assert data["distance_to_target_meters"] > 0
    assert data["stage"] == 1
    assert "stage_status" in data
    assert len(data["remaining_coordinates"]) > 0
