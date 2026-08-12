"""
ResQRoute AI - Main FastAPI System Integration Application
----------------------------------------------------------
Connects SUMO Traffic Simulation -> XGBoost Travel Time Predictor -> NetworkX Road Network -> Arrival-Time-Aware A* Router.
Provides 12 REST endpoints with Pydantic validation, Python logging, dynamic rerouting, and modular service controllers.
"""

import os
import sys
import time
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

# Ensure project root is in sys.path
root_path = Path(__file__).resolve().parent.parent.parent
if str(root_path) not in sys.path:
    sys.path.insert(0, str(root_path))

from backend.app.schemas import (
    SystemStatusResponse,
    HealthCheckResponse,
    TrafficStatusResponse,
    TrafficSegmentItem,
    RouteRequest,
    RouteResponse,
    PredictRequest,
    PredictResponse,
    RerouteRequest,
    RerouteResponse,
    SimulationStartRequest,
    SimulationControlResponse,
    SimulationStatusResponse,
    ModelMetricsResponse,
    ComparisonResponse,
    EmergencyRouteRequest,
    TwoStageRouteResponse,
    VehicleLocationRequest,
    VehicleLocationResponse,
)



from backend.app.services.ml_service import ml_service
from backend.app.services.routing_service import routing_service
from backend.app.services.simulation_service import simulation_service

# Configure Python logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("resqroute")

app = FastAPI(
    title="ResQRoute AI API",
    description="System Integration API for Arrival-Time-Aware Predictive Emergency Routing System",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Enable CORS for local development frontend
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

start_time = time.time()


# Custom Exception Handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Global Exception on {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": f"Internal system error: {str(exc)}"},
    )


# Root Endpoint
@app.get("/", tags=["Root"])
def read_root() -> Dict[str, Any]:
    return {
        "project": "ResQRoute AI",
        "description": "Arrival-Time-Aware Predictive Emergency Routing System",
        "phase": "Phase 11 - Dynamic Rerouting & System Integration",
        "health_check": "/api/health",
        "status": "/api/status",
        "documentation": "/docs",
    }


# Health Check
@app.get("/api/health", response_model=HealthCheckResponse, tags=["Health"])
def health_check() -> HealthCheckResponse:
    return HealthCheckResponse(
        status="ok",
        service="ResQRoute AI Backend",
        version="1.0.0",
        timestamp=datetime.now(timezone.utc).isoformat(),
        uptime_seconds=round(time.time() - start_time, 2),
        environment="development",
    )


# 1. System Operational Status
@app.get("/api/status", response_model=SystemStatusResponse, tags=["System"])
def get_system_status() -> SystemStatusResponse:
    logger.info("Handling GET /api/status request")
    graph_loaded = routing_service.road_manager.graph is not None
    nodes_cnt = len(routing_service.road_manager.graph.nodes) if graph_loaded else 0
    edges_cnt = len(routing_service.road_manager.graph.edges) if graph_loaded else 0

    return SystemStatusResponse(
        status="ok",
        service="ResQRoute AI System API",
        version="1.0.0",
        timestamp=datetime.now(timezone.utc).isoformat(),
        uptime_seconds=round(time.time() - start_time, 2),
        environment="development",
        graph_loaded=graph_loaded,
        nodes_count=nodes_cnt,
        edges_count=edges_cnt,
        ml_model_loaded=ml_service.is_model_loaded(),
    )


# 2. Live Corridor Traffic Status
@app.get("/api/traffic", response_model=TrafficStatusResponse, tags=["Traffic"])
def get_traffic_status() -> TrafficStatusResponse:
    logger.info("Handling GET /api/traffic request")
    raw_segments = routing_service.get_traffic_corridor_status()
    items = [TrafficSegmentItem(**seg) for seg in raw_segments]
    return TrafficStatusResponse(
        total_segments=len(items),
        timestamp=datetime.now(timezone.utc).isoformat(),
        segments=items,
    )


# 3. Calculate Predictive Emergency Route
@app.post("/api/route", response_model=RouteResponse, tags=["Routing"])
def calculate_route(req: RouteRequest) -> RouteResponse:
    logger.info(f"Handling POST /api/route for vehicle '{req.emergency_vehicle_type}'")
    dep_time = req.departure_time or datetime.now().isoformat()
    result = routing_service.compute_predictive_route(
        source_lat=req.source_lat,
        source_lon=req.source_lon,
        dest_lat=req.dest_lat,
        dest_lon=req.dest_lon,
        departure_time=dep_time,
        vehicle_type=req.emergency_vehicle_type or "Ambulance",
        traffic_state={"scenario": req.traffic_scenario},
    )
    return RouteResponse(**result)


# 3b. Two-Stage Custom Emergency Route (Phase 2)
@app.post("/api/emergency-route", response_model=TwoStageRouteResponse, tags=["Routing"])
def calculate_emergency_route(req: EmergencyRouteRequest) -> TwoStageRouteResponse:
    logger.info("Handling POST /api/emergency-route for 2-stage custom location routing")
    dep_time = req.departure_time or datetime.now().isoformat()
    result = routing_service.compute_two_stage_emergency_route(
        station={"lat": req.station.lat, "lon": req.station.lon},
        incident={"lat": req.incident.lat, "lon": req.incident.lon},
        hospital={"lat": req.hospital.lat, "lon": req.hospital.lon},
        departure_time=dep_time,
        vehicle_type=req.emergency_vehicle_type or "Ambulance",
    )
    return TwoStageRouteResponse(**result)


# 3c. Live Emergency Vehicle Tracking (Phase 3)
@app.post("/api/vehicle/location", response_model=VehicleLocationResponse, tags=["Tracking"])
def update_vehicle_location(req: VehicleLocationRequest) -> VehicleLocationResponse:
    logger.info(f"Handling POST /api/vehicle/location lat={req.latitude}, lon={req.longitude}, stage={req.stage}")
    target_dict = {"lat": req.target_destination.lat, "lon": req.target_destination.lon} if req.target_destination else None
    result = routing_service.process_live_vehicle_location(
        latitude=req.latitude,
        longitude=req.longitude,
        timestamp=req.timestamp,
        speed=req.speed or 0.0,
        heading=req.heading or 0.0,
        accuracy=req.accuracy or 10.0,
        stage=req.stage or 1,
        target_destination=target_dict,
    )
    return VehicleLocationResponse(**result)




# 4. Dynamic Mid-Journey Reroute Evaluation (Phase 11)
@app.post("/api/routing/reroute", response_model=RerouteResponse, tags=["Routing"])
def evaluate_reroute(req: RerouteRequest) -> RerouteResponse:
    logger.info(f"Handling POST /api/routing/reroute from node {req.current_node} to {req.destination_node}")
    res = routing_service.evaluate_dynamic_reroute(
        current_node=req.current_node,
        destination_node=req.destination_node,
        current_time=req.current_time,
        traffic_state=req.traffic_state or {},
        current_remaining_route=req.current_remaining_route,
        current_remaining_eta_seconds=req.current_remaining_eta_seconds,
        threshold_seconds=req.threshold_seconds or 45.0,
    )
    return RerouteResponse(**res)


# 5. Dynamic Rerouting Event Log History (Phase 11)
@app.get("/api/routing/reroute-events", tags=["Routing"])
def get_reroute_event_history() -> List[Dict[str, Any]]:
    logger.info("Handling GET /api/routing/reroute-events")
    return routing_service.get_reroute_event_history()


# 6. Standalone Travel Time Inference
@app.post("/api/predict", response_model=PredictResponse, tags=["Machine Learning"])
def predict_segment(req: PredictRequest) -> PredictResponse:
    logger.info(f"Handling POST /api/predict for segment '{req.segment_id}' at '{req.target_time}'")
    pred_sec = ml_service.predict_segment_travel_time(
        segment_id=req.segment_id,
        target_time=req.target_time,
        traffic_state=req.traffic_state,
    )
    return PredictResponse(
        segment_id=req.segment_id,
        target_time=req.target_time,
        predicted_travel_time_seconds=pred_sec,
        predicted_travel_time_minutes=round(pred_sec / 60.0, 2),
    )


# 7. Start SUMO Simulation
@app.post("/api/simulation/start", response_model=SimulationControlResponse, tags=["Simulation"])
def start_simulation(req: SimulationStartRequest) -> SimulationControlResponse:
    logger.info(f"Handling POST /api/simulation/start scenario '{req.scenario_name}'")
    res = simulation_service.start(req.scenario_name or "congestion_after_departure")
    return SimulationControlResponse(**res)


# 8. Pause SUMO Simulation
@app.post("/api/simulation/pause", response_model=SimulationControlResponse, tags=["Simulation"])
def pause_simulation() -> SimulationControlResponse:
    logger.info("Handling POST /api/simulation/pause")
    res = simulation_service.pause()
    return SimulationControlResponse(**res)


# 9. Reset SUMO Simulation
@app.post("/api/simulation/reset", response_model=SimulationControlResponse, tags=["Simulation"])
def reset_simulation() -> SimulationControlResponse:
    logger.info("Handling POST /api/simulation/reset")
    res = simulation_service.reset()
    return SimulationControlResponse(**res)


# 10. Get SUMO Simulation Status
@app.get("/api/simulation/status", response_model=SimulationStatusResponse, tags=["Simulation"])
def get_simulation_status() -> SimulationStatusResponse:
    logger.info("Handling GET /api/simulation/status")
    res = simulation_service.get_status()
    return SimulationStatusResponse(**res)


# 11. Get ML Model Performance Metrics
@app.get("/api/model/metrics", response_model=ModelMetricsResponse, tags=["Machine Learning"])
def get_model_metrics() -> ModelMetricsResponse:
    logger.info("Handling GET /api/model/metrics")
    metrics = ml_service.get_model_metrics()
    return ModelMetricsResponse(**metrics)


# 12. Get Strategy Results Comparison
@app.get("/api/results/comparison", response_model=ComparisonResponse, tags=["Routing"])
def get_results_comparison(
    source_lat: float = 13.0850,
    source_lon: float = 80.2100,
    dest_lat: float = 13.0800,
    dest_lon: float = 80.2780,
    departure_time: Optional[str] = "2026-08-01T08:00:00",
) -> ComparisonResponse:
    logger.info("Handling GET /api/results/comparison")
    res = routing_service.compare_strategies(
        source_lat=source_lat,
        source_lon=source_lon,
        dest_lat=dest_lat,
        dest_lon=dest_lon,
        departure_time=departure_time or datetime.now().isoformat(),
    )
    return ComparisonResponse(**res)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
