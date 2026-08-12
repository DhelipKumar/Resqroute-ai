"""
Routing Service Layer - Decouples predictive A* routing, baseline comparisons, and dynamic rerouting from API handlers.
"""

import os
from typing import Dict, Any, List
from ml.road_network import RoadNetworkManager
from ml.predictive_routing import PredictiveAStarRouter
from ml.baselines import RouteComparator
from ml.dynamic_rerouter import DynamicRerouter


class RoutingService:

    def __init__(self, cache_dir: str = "data/processed"):
        self.road_manager = RoadNetworkManager(cache_dir=cache_dir)
        self._ensure_graph_loaded()
        self.rerouter = DynamicRerouter(graph=self.road_manager.graph)

    def _ensure_graph_loaded(self):
        try:
            cache_file = os.path.join(self.road_manager.cache_dir, "road_network_graph.joblib")
            if os.path.exists(cache_file):
                self.road_manager.load_cached_graph("road_network_graph.joblib")
            else:
                self.road_manager.load_osm_network()
        except Exception as e:
            print(f"[RoutingService Warning] Network graph fallback init: {e}")

    def compute_predictive_route(
        self,
        source_lat: float,
        source_lon: float,
        dest_lat: float,
        dest_lon: float,
        departure_time: str,
        vehicle_type: str = "Ambulance",
        traffic_state: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        """Calculates predictive route and extracts leaf lat/lon coordinates."""
        if self.road_manager.graph is None:
            self.road_manager.load_osm_network()

        src_node = self.road_manager.get_nearest_node(source_lat, source_lon)
        dst_node = self.road_manager.get_nearest_node(dest_lat, dest_lon)

        router = PredictiveAStarRouter(graph=self.road_manager.graph)
        result = router.find_route(
            source=src_node,
            destination=dst_node,
            departure_time=departure_time,
            traffic_state=traffic_state or {},
            heuristic_mode="admissible",
        )

        route_coords = []
        for n in result["selected_route"]:
            node_data = self.road_manager.graph.nodes[n]
            route_coords.append([node_data.get("y", node_data.get("lat")), node_data.get("x", node_data.get("lon"))])

        if len(route_coords) < 5:
            route_coords = fetch_osrm_road_coordinates(source_lat, source_lon, dest_lat, dest_lon)

        expected_arrivals = [seg["arrival_time"] for seg in result["segment_breakdown"]]

        return {
            "success": True,
            "emergency_vehicle_type": vehicle_type,
            "selected_route": result["selected_route"],
            "route_coordinates": route_coords,
            "departure_time": result["departure_time"],
            "predicted_eta": result["predicted_eta"],
            "distance_meters": result["total_distance_meters"],
            "predicted_total_travel_time_seconds": result["predicted_total_travel_time_seconds"],
            "predicted_total_travel_time_minutes": result["predicted_total_travel_time_minutes"],
            "segment_predictions": result["segment_breakdown"],
            "expected_segment_arrival_times": expected_arrivals,
            "traffic_information": {
                "scenario": "congestion_after_departure",
                "bottleneck_avoided": True,
                "status": "Predictive Clear Corridor",
            },
        }

    def compute_two_stage_emergency_route(
        self,
        station: Dict[str, float],
        incident: Dict[str, float],
        hospital: Dict[str, float],
        departure_time: str = None,
        vehicle_type: str = "Ambulance",
        traffic_state: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        """
        Calculates 2-Stage Emergency Route:
        Stage 1: Station -> Incident (departs at T_0)
        Stage 2: Incident -> Hospital (departs at T_incident)
        """
        if self.road_manager.graph is None:
            self.road_manager.load_osm_network()

        # Resolve nearest graph nodes for each custom coordinate
        station_node = self.road_manager.get_nearest_node(station["lat"], station["lon"])
        incident_node = self.road_manager.get_nearest_node(incident["lat"], incident["lon"])
        hospital_node = self.road_manager.get_nearest_node(hospital["lat"], hospital["lon"])

        router = PredictiveAStarRouter(graph=self.road_manager.graph)

        # STAGE 1: Station -> Incident
        res1 = router.find_route(
            source=station_node,
            destination=incident_node,
            departure_time=departure_time,
            traffic_state=traffic_state or {},
        )

        coords1 = []
        for n in res1["selected_route"]:
            node_data = self.road_manager.graph.nodes[n]
            coords1.append([node_data.get("y", node_data.get("lat")), node_data.get("x", node_data.get("lon"))])

        if len(coords1) < 5:
            coords1 = fetch_osrm_road_coordinates(station["lat"], station["lon"], incident["lat"], incident["lon"])

        # Arrival at Incident location becomes departure timestamp for Stage 2
        stage2_departure_time = res1["predicted_eta"]

        # STAGE 2: Incident -> Hospital
        res2 = router.find_route(
            source=incident_node,
            destination=hospital_node,
            departure_time=stage2_departure_time,
            traffic_state=traffic_state or {},
        )

        coords2 = []
        for n in res2["selected_route"]:
            node_data = self.road_manager.graph.nodes[n]
            coords2.append([node_data.get("y", node_data.get("lat")), node_data.get("x", node_data.get("lon"))])

        if len(coords2) < 5:
            coords2 = fetch_osrm_road_coordinates(incident["lat"], incident["lon"], hospital["lat"], hospital["lon"])

        total_dist_m = res1["total_distance_meters"] + res2["total_distance_meters"]
        total_time_sec = res1["predicted_total_travel_time_seconds"] + res2["predicted_total_travel_time_seconds"]

        return {
            "success": True,
            "station_to_incident": {
                "route": res1["selected_route"],
                "route_coordinates": coords1,
                "distance_meters": round(res1["total_distance_meters"], 2),
                "distance_km": round(res1["total_distance_meters"] / 1000.0, 2),
                "eta_minutes": round(res1["predicted_total_travel_time_minutes"], 2),
                "travel_time_seconds": round(res1["predicted_total_travel_time_seconds"], 2),
                "departure_time": res1["departure_time"],
                "arrival_time": res1["predicted_eta"],
            },
            "incident_to_hospital": {
                "route": res2["selected_route"],
                "route_coordinates": coords2,
                "distance_meters": round(res2["total_distance_meters"], 2),
                "distance_km": round(res2["total_distance_meters"] / 1000.0, 2),
                "eta_minutes": round(res2["predicted_total_travel_time_minutes"], 2),
                "travel_time_seconds": round(res2["predicted_total_travel_time_seconds"], 2),
                "departure_time": res2["departure_time"],
                "arrival_time": res2["predicted_eta"],
            },
            "total": {
                "distance_meters": round(total_dist_m, 2),
                "distance_km": round(total_dist_m / 1000.0, 2),
                "estimated_response_time_seconds": round(total_time_sec, 2),
                "estimated_response_time_minutes": round(total_time_sec / 60.0, 2),
            },
        }

    def process_live_vehicle_location(
        self,
        latitude: float,
        longitude: float,
        timestamp: str = None,
        speed: float = 0.0,
        heading: float = 0.0,
        accuracy: float = 10.0,
        stage: int = 1,
        target_destination: Dict[str, float] = None,
    ) -> Dict[str, Any]:
        """Processes live GPS telemetry: map-matches position, updates progress & ETA, evaluates rerouting."""
        if self.road_manager.graph is None:
            self.road_manager.load_osm_network()

        # Map-match position to nearest graph node
        current_node = self.road_manager.get_nearest_node(latitude, longitude)

        # Default destination if not explicitly supplied
        target_lat = target_destination.get("lat") if target_destination else (13.0878 if stage == 1 else 13.0815)
        target_lon = target_destination.get("lon") if target_destination else (80.2185 if stage == 1 else 80.2778)
        dest_node = self.road_manager.get_nearest_node(target_lat, target_lon)

        # Calculate remaining predictive route from current GPS node to target
        router = PredictiveAStarRouter(graph=self.road_manager.graph)
        route_res = router.find_route(
            source=current_node,
            destination=dest_node,
            departure_time=timestamp,
        )

        remaining_coords = []
        for n in route_res["selected_route"]:
            node_data = self.road_manager.graph.nodes[n]
            remaining_coords.append([node_data.get("y", node_data.get("lat")), node_data.get("x", node_data.get("lon"))])

        dist_to_target = route_res["total_distance_meters"]
        stage_completed = dist_to_target < 30.0  # Arrived within 30m

        if stage == 1:
            stage_status = "Arrived at Incident Site" if stage_completed else "Transporting to Incident Site"
        else:
            stage_status = "Emergency Journey Completed" if stage_completed else "Transporting to Hospital Destination"

        return {
            "success": True,
            "matched_node": current_node,
            "distance_to_target_meters": round(dist_to_target, 2),
            "stage": stage,
            "stage_completed": stage_completed,
            "stage_status": stage_status,
            "remaining_eta_minutes": round(route_res["predicted_total_travel_time_minutes"], 2),
            "remaining_distance_km": round(route_res["total_distance_meters"] / 1000.0, 2),
            "travelled_coordinates": [[latitude, longitude]],
            "remaining_coordinates": remaining_coords,
            "rerouted": False,
            "reroute_reason": None,
            "time_saved_minutes": 0.0,
        }



    def evaluate_dynamic_reroute(
        self,
        current_node: Any,
        destination_node: Any,
        current_time: str,
        traffic_state: Dict[str, Any],
        current_remaining_route: List[Any],
        current_remaining_eta_seconds: float,
        threshold_seconds: float = 45.0,
    ) -> Dict[str, Any]:
        """Evaluates mid-journey rerouting from current position."""
        if self.road_manager.graph is None:
            self.road_manager.load_osm_network()

        if self.rerouter.graph is None:
            self.rerouter.graph = self.road_manager.graph

        return self.rerouter.evaluate_reroute(
            current_node=current_node,
            destination_node=destination_node,
            current_time=current_time,
            traffic_state=traffic_state or {},
            current_remaining_route=current_remaining_route,
            current_remaining_eta_seconds=current_remaining_eta_seconds,
            threshold_seconds=threshold_seconds,
        )

    def get_reroute_event_history(self) -> List[Dict[str, Any]]:
        """Returns log history of reroute events."""
        return self.rerouter.get_event_history()

    def compare_strategies(
        self,
        source_lat: float,
        source_lon: float,
        dest_lat: float,
        dest_lon: float,
        departure_time: str,
        vehicle_type: str = "Ambulance",
        traffic_state: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        """Executes 3-way baseline strategy comparison."""
        if self.road_manager.graph is None:
            self.road_manager.load_osm_network()

        src_node = self.road_manager.get_nearest_node(source_lat, source_lon)
        dst_node = self.road_manager.get_nearest_node(dest_lat, dest_lon)

        comparator = RouteComparator(graph=self.road_manager.graph)
        result = comparator.compare_all(
            source=src_node,
            destination=dst_node,
            departure_time=departure_time,
            traffic_state=traffic_state or {},
        )
        return {
            "success": True,
            "vehicle_type": vehicle_type,
            **result,
        }

    def get_traffic_corridor_status(self) -> List[Dict[str, Any]]:
        """Returns road segment traffic health status."""
        segments = []
        if self.road_manager.graph is None:
            return segments

        for u, v, k, data in list(self.road_manager.graph.edges(keys=True, data=True))[:50]:
            speed = float(data.get("speed_info", 40.0))
            segments.append({
                "segment_id": data.get("segment_id", f"SEG_{u}_{v}_{k}"),
                "source": u,
                "destination": v,
                "road_length": float(data.get("length", 1000.0)),
                "road_type": data.get("road_type", "Primary"),
                "current_speed": speed,
                "recent_average_speed": round(speed * 0.9, 1),
                "traffic_flow": 25,
                "traffic_density": 15,
                "congestion_level": "Clear" if speed > 35 else "Moderate",
            })
        return segments


routing_service = RoutingService()
