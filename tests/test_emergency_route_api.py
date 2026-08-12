import pytest
from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def test_calculate_emergency_route_endpoint():
    payload = {
        "incident": {"lat": 13.0878, "lon": 80.2185, "name": "Anna Nagar Incident Site"},
        "station": {"lat": 13.0850, "lon": 80.2100, "name": "108 Ambulance Station"},
        "hospital": {"lat": 13.0815, "lon": 80.2778, "name": "Rajiv Gandhi Hospital"},
        "departure_time": "2026-08-01T08:00:00",
        "emergency_vehicle_type": "Ambulance"
    }

    response = client.post("/api/emergency-route", json=payload)
    assert response.status_code == 200, f"Response text: {response.text}"
    
    data = response.json()
    assert data["success"] is True
    assert "station_to_incident" in data
    assert "incident_to_hospital" in data
    assert "total" in data

    # Verify Stage 1 details
    stage1 = data["station_to_incident"]
    assert len(stage1["route"]) > 0
    assert len(stage1["route_coordinates"]) > 0
    assert stage1["distance_km"] > 0
    assert stage1["travel_time_seconds"] > 0

    # Verify Stage 2 details
    stage2 = data["incident_to_hospital"]
    assert len(stage2["route"]) > 0
    assert len(stage2["route_coordinates"]) > 0
    assert stage2["distance_km"] > 0
    assert stage2["travel_time_seconds"] > 0

    # Verify Stage 2 departure equals Stage 1 arrival
    assert stage2["departure_time"] == stage1["arrival_time"]

    # Verify total summary
    total = data["total"]
    assert total["distance_km"] == round(stage1["distance_km"] + stage2["distance_km"], 2)
    assert total["estimated_response_time_seconds"] > 0
