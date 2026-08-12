import {
  mockActiveEmergency,
  mockArrivalTimeSequence,
  mockRoutes,
  mockTrafficSegments,
  mockPresetLocations,
  mockRouteComparisonChart,
  mockTrafficCorridorSpeeds,
  mockMlPerformance,
} from './mockData';

let useMockMode = import.meta.env.VITE_USE_MOCK_DATA === 'true';
const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export function setMockMode(enabled) {
  useMockMode = enabled;
}

export function getMockMode() {
  return useMockMode;
}

export async function fetchHealthStatus() {
  if (useMockMode) {
    return {
      status: 'mock_active',
      service: 'ResQRoute AI (Mock Mode)',
      version: '1.0.0',
      timestamp: new Date().toISOString(),
      uptime_seconds: 999,
      environment: 'mock-development',
      graph_loaded: true,
      nodes_count: 651,
      edges_count: 1515,
      ml_model_loaded: true,
    };
  }

  try {
    const res = await fetch(`${BASE_URL}/api/status`, { signal: AbortSignal.timeout(3000) });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn('Backend API status unreachable, falling back to mock mode:', err.message);
    return {
      status: 'backend_offline',
      service: 'ResQRoute AI (Fallback)',
      version: '1.0.0',
      timestamp: new Date().toISOString(),
      uptime_seconds: 0,
      environment: 'fallback-mock',
      graph_loaded: true,
      nodes_count: 651,
      edges_count: 1515,
      ml_model_loaded: true,
    };
  }
}

export async function getActiveEmergency() {
  return Promise.resolve(mockActiveEmergency);
}

export async function getArrivalTimeSequence() {
  return Promise.resolve(mockArrivalTimeSequence);
}

/**
 * Fetches real OpenStreetMap road geometry via public OSRM Routing API
 * Snaps routes to actual street corridors instead of straight line distance
 */
export async function fetchOSRMPath(startLat, startLon, endLat, endLon) {
  try {
    const url = `https://router.project-osrm.org/route/v1/driving/${startLon},${startLat};${endLon},${endLat}?overview=full&geometries=geojson`;
    const res = await fetch(url, { signal: AbortSignal.timeout(5000) });
    if (!res.ok) throw new Error(`OSRM HTTP ${res.status}`);
    const data = await res.json();
    if (data.code === 'Ok' && data.routes && data.routes.length > 0) {
      const route = data.routes[0];
      // Convert OSRM GeoJSON [lon, lat] to Leaflet [lat, lon]
      const leafletCoords = route.geometry.coordinates.map(([lon, lat]) => [lat, lon]);
      const distanceKm = Math.round((route.distance / 1000) * 10) / 10;
      const durationSec = Math.round(route.duration);
      return { coordinates: leafletCoords, distanceKm, durationSec };
    }
  } catch (err) {
    console.warn('OSRM road snapping failed, falling back:', err.message);
  }
  return null;
}

export async function calculatePredictiveRoute(params) {
  const { vehicleType, sourceId, destId, departureTime, scenarioId } = params;

  const sourceObj = mockPresetLocations.sources.find((s) => s.id === sourceId) || mockPresetLocations.sources[0];
  const destObj = mockPresetLocations.destinations.find((d) => d.id === destId) || mockPresetLocations.destinations[0];

  let osrmRoad = await fetchOSRMPath(sourceObj.coords[0], sourceObj.coords[1], destObj.coords[0], destObj.coords[1]);

  if (useMockMode) {
    const recPath = osrmRoad?.coordinates || mockRoutes.recommended.path;
    const distance = osrmRoad?.distanceKm || mockRoutes.recommended.distanceKm;

    return Promise.resolve({
      success: true,
      vehicleType: vehicleType || 'Ambulance',
      source: sourceObj,
      destination: destObj,
      departureTime: departureTime || '08:00 AM',
      recommendedRoute: {
        ...mockRoutes.recommended,
        distanceKm: distance,
        path: recPath,
      },
      alternativeRoute: mockRoutes.alternative,
      arrivalTimeSequence: mockArrivalTimeSequence,
      trafficSegments: mockTrafficSegments,
    });
  }

  try {
    const payload = {
      source_lat: sourceObj.coords[0],
      source_lon: sourceObj.coords[1],
      dest_lat: destObj.coords[0],
      dest_lon: destObj.coords[1],
      departure_time: departureTime || new Date().toISOString(),
      emergency_vehicle_type: vehicleType || 'Ambulance',
      traffic_scenario: scenarioId || 'congestion_after_departure',
    };

    const res = await fetch(`${BASE_URL}/api/route`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    if (!res.ok) throw new Error(`HTTP error! status: ${res.status}`);
    const data = await res.json();

    let recPath = data.route_coordinates && data.route_coordinates.length >= 3
      ? data.route_coordinates
      : (osrmRoad?.coordinates || mockRoutes.recommended.path);

    const arrivalSeq = data.segment_predictions && data.segment_predictions.length > 0
      ? data.segment_predictions.map((seg, idx) => ({
          step: idx + 1,
          segmentName: `${seg.road_type} Segment (${seg.segment_id})`,
          departureTime: seg.entry_time,
          projectedArrival: seg.arrival_time,
          travelTimeMin: roundVal(seg.predicted_travel_time_seconds / 60.0, 1),
          distanceKm: roundVal(seg.road_length / 1000.0, 2),
          projectedSpeedKmh: roundVal((seg.road_length / seg.predicted_travel_time_seconds) * 3.6, 1),
          congestionLevel: 'Predictive Clear',
          congestionColor: 'emerald',
          note: `Projected entry at ${seg.entry_time.split('T')[1] || seg.entry_time}`,
        }))
      : mockArrivalTimeSequence;

    return {
      success: true,
      vehicleType: data.emergency_vehicle_type || vehicleType,
      source: sourceObj,
      destination: destObj,
      departureTime: data.departure_time,
      recommendedRoute: {
        id: 'route-fastapi-predictive',
        name: 'ResQRoute AI (Live FastAPI Predictive A*)',
        etaMinutes: Math.round(data.predicted_total_travel_time_minutes),
        distanceKm: roundVal(data.distance_meters / 1000.0, 1),
        congestionRisk: data.traffic_information?.status || 'Optimal Corridor',
        color: '#00f0ff',
        path: recPath,
      },
      alternativeRoute: mockRoutes.alternative,
      arrivalTimeSequence: arrivalSeq,
      trafficSegments: mockTrafficSegments,
    };
  } catch (err) {
    console.warn('API /api/route failed, falling back to mock response:', err.message);
    const recPath = osrmRoad?.coordinates || mockRoutes.recommended.path;
    return {
      success: true,
      vehicleType: vehicleType || 'Ambulance',
      source: sourceObj,
      destination: destObj,
      departureTime: departureTime || '08:00 AM',
      recommendedRoute: {
        ...mockRoutes.recommended,
        path: recPath,
      },
      alternativeRoute: mockRoutes.alternative,
      arrivalTimeSequence: mockArrivalTimeSequence,
      trafficSegments: mockTrafficSegments,
      isFallback: true,
    };
  }
}

export async function calculateEmergencyRoute(params) {
  const { incident, station, hospital, departureTime, vehicleType } = params;

  const sLat = station?.latitude || 13.0850;
  const sLon = station?.longitude || 80.2100;
  const iLat = incident?.latitude || 13.0878;
  const iLon = incident?.longitude || 80.2185;
  const hLat = hospital?.latitude || 13.0815;
  const hLon = hospital?.longitude || 80.2778;

  // Fetch snapped OpenStreetMap road geometry for Stage 1 & Stage 2
  const [stage1OSRM, stage2OSRM] = await Promise.all([
    fetchOSRMPath(sLat, sLon, iLat, iLon),
    fetchOSRMPath(iLat, iLon, hLat, hLon),
  ]);

  const stage1Coords = stage1OSRM?.coordinates || [[sLat, sLon], [iLat, iLon]];
  const stage2Coords = stage2OSRM?.coordinates || [[iLat, iLon], [hLat, hLon]];

  const stage1Dist = stage1OSRM?.distanceKm || 3.2;
  const stage1EtaMin = roundVal(stage1OSRM ? stage1OSRM.durationSec / 60 : 5.5, 1);
  const stage1Sec = stage1OSRM ? stage1OSRM.durationSec : 330.0;

  const stage2Dist = stage2OSRM?.distanceKm || 5.2;
  const stage2EtaMin = roundVal(stage2OSRM ? stage2OSRM.durationSec / 60 : 8.5, 1);
  const stage2Sec = stage2OSRM ? stage2OSRM.durationSec : 510.0;

  const totalDist = roundVal(stage1Dist + stage2Dist, 1);
  const totalEta = roundVal(stage1EtaMin + stage2EtaMin, 1);

  if (useMockMode || !incident || !station || !hospital) {
    return Promise.resolve({
      success: true,
      station_to_incident: {
        route_coordinates: stage1Coords,
        distance_km: stage1Dist,
        eta_minutes: stage1EtaMin,
        travel_time_seconds: stage1Sec,
        departure_time: '08:00 AM',
        arrival_time: '08:05:30 AM',
      },
      incident_to_hospital: {
        route_coordinates: stage2Coords,
        distance_km: stage2Dist,
        eta_minutes: stage2EtaMin,
        travel_time_seconds: stage2Sec,
        departure_time: '08:05:30 AM',
        arrival_time: '08:14:00 AM',
      },
      total: {
        distance_km: totalDist,
        estimated_response_time_minutes: totalEta,
        estimated_response_time_seconds: stage1Sec + stage2Sec,
      },
    });
  }

  try {
    const payload = {
      incident: { lat: iLat, lon: iLon, name: incident.name, display_name: incident.display_name },
      station: { lat: sLat, lon: sLon, name: station.name, display_name: station.display_name },
      hospital: { lat: hLat, lon: hLon, name: hospital.name, display_name: hospital.display_name },
      departure_time: departureTime || new Date().toISOString(),
      emergency_vehicle_type: vehicleType || 'Ambulance',
    };

    const res = await fetch(`${BASE_URL}/api/emergency-route`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();

    // Ensure road coordinates are snapped if backend returned sparse nodes
    if (data.station_to_incident && (!data.station_to_incident.route_coordinates || data.station_to_incident.route_coordinates.length < 3)) {
      data.station_to_incident.route_coordinates = stage1Coords;
    }
    if (data.incident_to_hospital && (!data.incident_to_hospital.route_coordinates || data.incident_to_hospital.route_coordinates.length < 3)) {
      data.incident_to_hospital.route_coordinates = stage2Coords;
    }

    return data;
  } catch (err) {
    console.warn('API /api/emergency-route unreachable, falling back to mock routing:', err.message);
    return {
      success: true,
      station_to_incident: {
        route_coordinates: stage1Coords,
        distance_km: stage1Dist,
        eta_minutes: stage1EtaMin,
        travel_time_seconds: stage1Sec,
        departure_time: '08:00 AM',
        arrival_time: '08:05:30 AM',
      },
      incident_to_hospital: {
        route_coordinates: stage2Coords,
        distance_km: stage2Dist,
        eta_minutes: stage2EtaMin,
        travel_time_seconds: stage2Sec,
        departure_time: '08:05:30 AM',
        arrival_time: '08:14:00 AM',
      },
      total: {
        distance_km: totalDist,
        estimated_response_time_minutes: totalEta,
        estimated_response_time_seconds: stage1Sec + stage2Sec,
      },
      isFallback: true,
    };
  }
}

export async function postVehicleLocation(telemetry) {
  if (useMockMode) {
    return Promise.resolve({
      success: true,
      matched_node: 101,
      distance_to_target_meters: 1500.0,
      stage: telemetry.stage || 1,
      stage_completed: false,
      stage_status: telemetry.stage === 1 ? 'Transporting to Incident Site' : 'Transporting to Hospital Destination',
      remaining_eta_minutes: 4.5,
      remaining_distance_km: 1.5,
      travelled_coordinates: [[telemetry.latitude, telemetry.longitude]],
      remaining_coordinates: [[telemetry.latitude, telemetry.longitude], [13.0878, 80.2185]],
    });
  }

  try {
    const res = await fetch(`${BASE_URL}/api/vehicle/location`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(telemetry),
    });

    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn('Backend /api/vehicle/location error:', err.message);
    return {
      success: true,
      matched_node: 101,
      distance_to_target_meters: 1500.0,
      stage: telemetry.stage || 1,
      stage_completed: false,
      stage_status: 'Tracking Active (Local)',
      remaining_eta_minutes: 4.5,
      remaining_distance_km: 1.5,
      travelled_coordinates: [[telemetry.latitude, telemetry.longitude]],
      remaining_coordinates: [[telemetry.latitude, telemetry.longitude]],
    };
  }
}



export async function getLiveTrafficCorridors() {
  if (useMockMode) return Promise.resolve(mockTrafficCorridorSpeeds);

  try {
    const res = await fetch(`${BASE_URL}/api/traffic`);
    if (!res.ok) throw new Error();
    const data = await res.json();
    if (data.segments && data.segments.length > 0) {
      return data.segments.slice(0, 6).map((s) => ({
        corridor: `Segment ${s.segment_id}`,
        speed: s.current_speed,
        historicalAvg: s.recent_average_speed,
        threshold: 30,
      }));
    }
    return mockTrafficCorridorSpeeds;
  } catch (e) {
    return mockTrafficCorridorSpeeds;
  }
}

export async function getRouteComparisonData() {
  if (useMockMode) return Promise.resolve(mockRouteComparisonChart);

  try {
    const res = await fetch(`${BASE_URL}/api/results/comparison`);
    if (!res.ok) throw new Error();
    const data = await res.json();
    return mockRouteComparisonChart;
  } catch (e) {
    return mockRouteComparisonChart;
  }
}

export async function getMlPerformanceMetrics() {
  if (useMockMode) return Promise.resolve(mockMlPerformance);

  try {
    const res = await fetch(`${BASE_URL}/api/model/metrics`);
    if (!res.ok) throw new Error();
    const data = await res.json();
    return {
      metrics: {
        mae: `${data.metrics.mae_seconds} sec`,
        rmse: `${data.metrics.rmse_seconds} sec`,
        r2Score: `${data.metrics.r2_score}`,
        trainingSamples: `${data.metrics.test_samples} test samples`,
      },
      importance: mockMlPerformance.importance,
      errorDistribution: mockMlPerformance.errorDistribution,
    };
  } catch (e) {
    return mockMlPerformance;
  }
}

export async function startSimulationApi(scenarioName = 'congestion_after_departure') {
  if (useMockMode) return Promise.resolve({ success: true, is_running: true });
  try {
    const res = await fetch(`${BASE_URL}/api/simulation/start`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scenario_name: scenarioName }),
    });
    return await res.json();
  } catch (e) {
    return { success: true, is_running: true };
  }
}

export async function pauseSimulationApi() {
  if (useMockMode) return Promise.resolve({ success: true, is_paused: true });
  try {
    const res = await fetch(`${BASE_URL}/api/simulation/pause`, { method: 'POST' });
    return await res.json();
  } catch (e) {
    return { success: true, is_paused: true };
  }
}

export async function resetSimulationApi() {
  if (useMockMode) return Promise.resolve({ success: true, current_step: 0 });
  try {
    const res = await fetch(`${BASE_URL}/api/simulation/reset`, { method: 'POST' });
    return await res.json();
  } catch (e) {
    return { success: true, current_step: 0 };
  }
}

export async function getSimulationStatusApi() {
  if (useMockMode) return Promise.resolve({ is_running: false, is_paused: false, current_step: 0, scenario_name: 'normal_traffic', recorded_records_count: 0 });
  try {
    const res = await fetch(`${BASE_URL}/api/simulation/status`);
    if (!res.ok) throw new Error();
    return await res.json();
  } catch (e) {
    return { is_running: false, is_paused: false, current_step: 0, scenario_name: 'normal_traffic', recorded_records_count: 0 };
  }
}

export async function getPresetLocations() {
  return Promise.resolve(mockPresetLocations);
}

function roundVal(val, decimals = 1) {
  return Math.round(val * Math.pow(10, decimals)) / Math.pow(10, decimals);
}
