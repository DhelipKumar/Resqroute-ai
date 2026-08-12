/**
 * ResQRoute AI - Mock Data Service
 * Isolated mock datasets for Phase 2 Frontend Emergency Control Dashboard
 */

export const mockActiveEmergency = {
  id: "EMG-2026-9041",
  vehicleType: "Ambulance",
  vehicleId: "AMB-104 (Cardiac Emergency Unit)",
  sourceName: "Anna Nagar West Depot",
  sourceCoords: [13.0850, 80.2100],
  destinationName: "City General Hospital (Rajiv Gandhi)",
  destinationCoords: [13.0800, 80.2780],
  departureTime: "08:00 AM",
  predictedEta: "14 min (08:14 AM)",
  distanceKm: 8.4,
  trafficStatus: "Optimal (Peak Surge Avoided)",
  reroutesCount: 2,
  urgencyLevel: "CRITICAL (Level 1)",
  patientCondition: "Acute Myocardial Infarction",
};

export const mockArrivalTimeSequence = [
  {
    step: 1,
    segmentName: "Poonamallee High Rd (Section A)",
    departureTime: "08:00 AM",
    projectedArrival: "08:04 AM",
    travelTimeMin: 4,
    distanceKm: 2.8,
    projectedSpeedKmh: 48,
    congestionLevel: "Light",
    congestionColor: "emerald",
    note: "Normal speed flow at departure time",
  },
  {
    step: 2,
    segmentName: "EVR Periyar Salai (Section B)",
    departureTime: "08:04 AM",
    projectedArrival: "08:09 AM",
    travelTimeMin: 5,
    distanceKm: 3.1,
    projectedSpeedKmh: 34,
    congestionLevel: "Moderate",
    congestionColor: "amber",
    note: "Slight density surge developing around 08:07 AM",
  },
  {
    step: 3,
    segmentName: "Central Hospital Flyover Bypass (Section C)",
    departureTime: "08:09 AM",
    projectedArrival: "08:14 AM",
    travelTimeMin: 5,
    distanceKm: 2.5,
    projectedSpeedKmh: 42,
    congestionLevel: "Predictive Clear",
    congestionColor: "emerald",
    note: "Avoided Main Junction bottleneck which peaks at 08:12 AM",
  },
];

export const mockRoutes = {
  recommended: {
    id: "route-predictive-a-star",
    name: "ResQRoute AI (Arrival-Time-Aware A*)",
    etaMinutes: 14,
    distanceKm: 8.4,
    averageSpeedKmh: 41.2,
    congestionRisk: "Low",
    color: "#00f0ff", // Neon Cyan
    path: [
      [13.0850, 80.2100], // Anna Nagar Depot
      [13.0842, 80.2240], // Kilpauk Junction
      [13.0830, 80.2410], // Dasaprakash Flyover
      [13.0845, 80.2590], // Egmore Bypass
      [13.0800, 80.2780], // City General Hospital
    ],
  },
  alternative: {
    id: "route-static-shortest",
    name: "Standard Shortest Path (Static Dijkstra / A*)",
    etaMinutes: 23,
    distanceKm: 7.8,
    averageSpeedKmh: 20.3,
    congestionRisk: "Critical Bottleneck at 08:10 AM",
    color: "#ff2a5f", // Neon Red/Orange
    path: [
      [13.0850, 80.2100], // Anna Nagar Depot
      [13.0770, 80.2280], // Aminjikarai Bottleneck
      [13.0710, 80.2490], // Chetpet Signal Surge
      [13.0760, 80.2690], // Park Town Gridlock
      [13.0800, 80.2780], // City General Hospital
    ],
  },
};

export const mockTrafficSegments = [
  {
    id: "seg-101",
    name: "Poonamallee Corridor",
    coords: [[13.0850, 80.2100], [13.0842, 80.2240]],
    speedKmh: 48,
    congestion: "Light",
    color: "#10b981", // Green
  },
  {
    id: "seg-102",
    name: "EVR Salai Central",
    coords: [[13.0842, 80.2240], [13.0830, 80.2410]],
    speedKmh: 34,
    congestion: "Moderate",
    color: "#f59e0b", // Amber
  },
  {
    id: "seg-103",
    name: "Chetpet Signal Corridor",
    coords: [[13.0770, 80.2280], [13.0710, 80.2490]],
    speedKmh: 14,
    congestion: "Heavy Surge",
    color: "#ef4444", // Red
  },
  {
    id: "seg-104",
    name: "Hospital Flyover Bypass",
    coords: [[13.0845, 80.2590], [13.0800, 80.2780]],
    speedKmh: 42,
    congestion: "Clear",
    color: "#10b981", // Green
  },
];

export const mockPresetLocations = {
  sources: [
    { id: "s1", name: "Anna Nagar West Depot", coords: [13.0850, 80.2100] },
    { id: "s2", name: "T. Nagar Fire Station", coords: [13.0418, 80.2341] },
    { id: "s3", name: "Guindy Emergency Response Hub", coords: [13.0067, 80.2020] },
    { id: "s4", name: "Adyar Trauma Dispatch", coords: [13.0012, 80.2565] },
  ],
  destinations: [
    { id: "d1", name: "City General Hospital (Rajiv Gandhi)", coords: [13.0800, 80.2780] },
    { id: "d2", name: "Apollo Main Hospital (Greams Rd)", coords: [13.0603, 80.2512] },
    { id: "d3", name: "Fortis Malar Hospital (Adyar)", coords: [13.0060, 80.2570] },
    { id: "d4", name: "MIOT International (Manapakkam)", coords: [13.0235, 80.1870] },
  ],
  scenarios: [
    { id: "sc1", name: "Normal Morning Flow", congestionFactor: 1.0 },
    { id: "sc2", name: "Rush Hour Peak (08:00 - 09:30 AM)", congestionFactor: 1.6 },
    { id: "sc3", name: "Major Junction Incident Congestion", congestionFactor: 2.2 },
    { id: "sc4", name: "Dynamic Rain Surge", congestionFactor: 1.9 },
  ],
};

export const mockRouteComparisonChart = [
  { time: "08:00 AM", predictiveETA: 14, staticETA: 14, liveGoogleETA: 14 },
  { time: "08:05 AM", predictiveETA: 14.2, staticETA: 16.5, liveGoogleETA: 15.8 },
  { time: "08:10 AM", predictiveETA: 14.5, staticETA: 21.0, liveGoogleETA: 19.4 },
  { time: "08:15 AM", predictiveETA: 14.8, staticETA: 23.5, liveGoogleETA: 22.1 },
  { time: "08:20 AM", predictiveETA: 15.0, staticETA: 25.2, liveGoogleETA: 24.0 },
  { time: "08:25 AM", predictiveETA: 14.6, staticETA: 22.0, liveGoogleETA: 20.5 },
];

export const mockTrafficCorridorSpeeds = [
  { corridor: "Poonamallee High Rd", speed: 48, historicalAvg: 40, threshold: 30 },
  { corridor: "EVR Periyar Salai", speed: 34, historicalAvg: 38, threshold: 30 },
  { corridor: "Chetpet Arterial", speed: 14, historicalAvg: 32, threshold: 30 },
  { corridor: "Mount Road (Anna Salai)", speed: 28, historicalAvg: 35, threshold: 30 },
  { corridor: "GST Road Guindy", speed: 42, historicalAvg: 41, threshold: 30 },
  { corridor: "Adyar Bridge Bypass", speed: 45, historicalAvg: 43, threshold: 30 },
];

export const mockMlPerformance = {
  metrics: {
    mae: "0.82 min",
    rmse: "1.14 min",
    r2Score: "0.942",
    trainingSamples: "142,500 segments",
  },
  importance: [
    { feature: "Projected Segment Arrival Time", weight: 0.38 },
    { feature: "Historical Link Speed (T-15m)", weight: 0.24 },
    { feature: "Time of Day (Minute of Day)", weight: 0.16 },
    { feature: "Day of Week", weight: 0.11 },
    { feature: "Upstream Queue Density", weight: 0.07 },
    { feature: "Weather / Incident Flag", weight: 0.04 },
  ],
  errorDistribution: [
    { range: "< 0.5 min", percentage: 68 },
    { range: "0.5 - 1.0 min", percentage: 22 },
    { range: "1.0 - 2.0 min", percentage: 7 },
    { range: "> 2.0 min", percentage: 3 },
  ],
};
