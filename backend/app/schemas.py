"""
ResQRoute AI - Pydantic Request & Response Schemas
--------------------------------------------------
Defines validated data models for system status, traffic, predictive routing,
XGBoost inference, SUMO simulation control, baseline comparisons, and dynamic rerouting.
"""

from typing import Dict, Any, List, Optional, Union
from pydantic import BaseModel, Field, field_validator


class SystemStatusResponse(BaseModel):
    status: str = Field(default="ok")
    service: str = Field(default="ResQRoute AI System API")
    version: str = Field(default="1.0.0")
    timestamp: str
    uptime_seconds: float
    environment: str
    graph_loaded: bool
    nodes_count: int
    edges_count: int
    ml_model_loaded: bool


class HealthCheckResponse(BaseModel):
    status: str
    service: str
    version: str
    timestamp: str
    uptime_seconds: float
    environment: str


class TrafficSegmentItem(BaseModel):
    segment_id: str
    source: Optional[Union[int, str]] = None
    destination: Optional[Union[int, str]] = None
    road_length: float
    road_type: str
    current_speed: float
    recent_average_speed: float
    traffic_flow: int
    traffic_density: int
    congestion_level: str


class TrafficStatusResponse(BaseModel):
    total_segments: int
    timestamp: str
    segments: List[TrafficSegmentItem]


class RouteRequest(BaseModel):
    source_lat: float = Field(13.0850, description="Source latitude")
    source_lon: float = Field(80.2100, description="Source longitude")
    dest_lat: float = Field(13.0800, description="Destination latitude")
    dest_lon: float = Field(80.2780, description="Destination longitude")
    departure_time: Optional[str] = Field(None, description="ISO departure timestamp")
    emergency_vehicle_type: Optional[str] = Field("Ambulance", description="Ambulance or Fire Engine")
    traffic_scenario: Optional[str] = Field("congestion_after_departure", description="Traffic scenario name")

    @field_validator("source_lat", "dest_lat")
    @classmethod
    def validate_latitude(cls, v):
        if not (-90.0 <= v <= 90.0):
            raise ValueError("Latitude must be between -90.0 and 90.0 degrees.")
        return v

    @field_validator("source_lon", "dest_lon")
    @classmethod
    def validate_longitude(cls, v):
        if not (-180.0 <= v <= 180.0):
            raise ValueError("Longitude must be between -180.0 and 180.0 degrees.")
        return v


class SegmentPredictionDetail(BaseModel):
    segment_id: str
    source: Optional[Union[int, str]] = None
    destination: Optional[Union[int, str]] = None
    road_type: str
    road_length: float
    entry_time: str
    arrival_time: str
    predicted_travel_time_seconds: float


class RouteResponse(BaseModel):
    success: bool
    emergency_vehicle_type: str
    selected_route: List[Union[int, str]]
    route_coordinates: List[List[float]]
    departure_time: str
    predicted_eta: str
    distance_meters: float
    predicted_total_travel_time_seconds: float
    predicted_total_travel_time_minutes: float
    segment_predictions: List[SegmentPredictionDetail]
    expected_segment_arrival_times: List[str]
    traffic_information: Dict[str, Any]


class PredictRequest(BaseModel):
    segment_id: str = Field("SEG_101", description="Segment ID")
    target_time: str = Field("2026-08-01T08:15:00", description="Projected arrival time")
    traffic_state: Dict[str, Any] = Field(
        default_factory=lambda: {
            "current_speed": 40.0,
            "recent_average_speed": 38.0,
            "traffic_flow": 25,
            "traffic_density": 15,
            "road_length": 1200.0,
            "road_type": "Primary",
            "prediction_horizon": 10,
        }
    )


class PredictResponse(BaseModel):
    segment_id: str
    target_time: str
    predicted_travel_time_seconds: float
    predicted_travel_time_minutes: float


class RerouteRequest(BaseModel):
    current_node: Union[int, str] = Field(101, description="Current vehicle node ID")
    destination_node: Union[int, str] = Field(109, description="Destination node ID")
    current_time: str = Field("2026-08-01T08:05:00", description="ISO timestamp")
    traffic_state: Optional[Dict[str, Any]] = Field(default_factory=dict)
    current_remaining_route: List[Union[int, str]] = Field(default_factory=list)
    current_remaining_eta_seconds: float = Field(600.0, description="Remaining ETA seconds on existing route")
    threshold_seconds: Optional[float] = Field(45.0, description="Reroute time savings threshold in seconds")


class RerouteEventItem(BaseModel):
    reroute_timestamp: str
    reason: str
    previous_route: List[Union[int, str]]
    new_route: List[Union[int, str]]
    previous_eta: str
    new_eta: str
    predicted_time_saved_seconds: float
    predicted_time_saved_minutes: float


class RerouteResponse(BaseModel):
    rerouted: bool
    reason: str
    predicted_time_saved_seconds: float
    event: Optional[Dict[str, Any]] = None
    new_route_result: Optional[Dict[str, Any]] = None


class SimulationStartRequest(BaseModel):
    scenario_name: Optional[str] = Field("congestion_after_departure", description="Scenario name")


class SimulationControlResponse(BaseModel):
    success: bool
    action: str
    scenario_name: str
    current_step: int
    is_running: bool
    is_paused: bool


class SimulationStatusResponse(BaseModel):
    is_running: bool
    is_paused: bool
    current_step: int
    scenario_name: str
    recorded_records_count: int


class ModelMetricsResponse(BaseModel):
    model: str
    metrics: Dict[str, Any]
    config: Dict[str, Any]
    feature_names: List[str]


class ComparisonResponse(BaseModel):
    success: bool
    comparison_summary: Dict[str, Any]
    strategies: Dict[str, Any]


# ==========================================
# PHASE 2: TWO-STAGE EMERGENCY ROUTE MODELS
# ==========================================

class LocationCoords(BaseModel):
    lat: float = Field(..., description="Latitude coordinate")
    lon: float = Field(..., description="Longitude coordinate")
    name: Optional[str] = Field(None, description="Location short name")
    display_name: Optional[str] = Field(None, description="Location full address")


class EmergencyRouteRequest(BaseModel):
    incident: LocationCoords = Field(..., description="Incident location coordinates")
    station: LocationCoords = Field(..., description="Ambulance station location coordinates")
    hospital: LocationCoords = Field(..., description="Hospital destination coordinates")
    departure_time: Optional[str] = Field(None, description="ISO departure timestamp (e.g. '08:00')")
    emergency_vehicle_type: Optional[str] = Field("Ambulance", description="Vehicle type")


class RouteStageDetail(BaseModel):
    route: List[Union[int, str]]
    route_coordinates: List[List[float]]
    distance_meters: float
    distance_km: float
    eta_minutes: float
    travel_time_seconds: float
    departure_time: str
    arrival_time: str


class TwoStageRouteResponse(BaseModel):
    success: bool
    station_to_incident: RouteStageDetail
    incident_to_hospital: RouteStageDetail
    total: Dict[str, Any]


# ==========================================
# PHASE 3: LIVE VEHICLE TRACKING MODELS
# ==========================================

class VehicleLocationRequest(BaseModel):
    latitude: float = Field(..., description="Current GPS latitude")
    longitude: float = Field(..., description="Current GPS longitude")
    timestamp: Optional[str] = Field(None, description="ISO timestamp")
    speed: Optional[float] = Field(0.0, description="Current speed in km/h or m/s")
    heading: Optional[float] = Field(0.0, description="Heading direction in degrees")
    accuracy: Optional[float] = Field(10.0, description="GPS accuracy radius in meters")
    stage: Optional[int] = Field(1, description="Emergency stage: 1 (Station -> Incident), 2 (Incident -> Hospital)")
    target_destination: Optional[LocationCoords] = Field(None, description="Target destination coordinates")


class VehicleLocationResponse(BaseModel):
    success: bool
    matched_node: Union[int, str]
    distance_to_target_meters: float
    stage: int
    stage_completed: bool
    stage_status: str
    remaining_eta_minutes: float
    remaining_distance_km: float
    travelled_coordinates: List[List[float]]
    remaining_coordinates: List[List[float]]
    rerouted: bool = False
    reroute_reason: Optional[str] = None
    time_saved_minutes: Optional[float] = 0.0


