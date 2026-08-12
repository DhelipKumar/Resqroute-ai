import React, { useState } from 'react';
import { Navigation, Clock, Activity, AlertCircle, CheckCircle2, Loader2, Play, RefreshCw } from 'lucide-react';
import LocationInputGroup from '../location/LocationInputGroup';
import EmergencyMap from '../map/EmergencyMap';
import MapLegend from '../map/MapLegend';
import LiveTrackingControls from '../tracking/LiveTrackingControls';
import RerouteNotificationBanner from '../panels/RerouteNotificationBanner';
import { reverseGeocode } from '../../services/geocodingService';
import { calculateEmergencyRoute } from '../../services/api';

export default function EmergencyRoutingView() {
  // Initial default locations (Chennai prototype)
  const [incidentLocation, setIncidentLocation] = useState({
    name: 'Anna Nagar Incident Site',
    display_name: '2nd Avenue, Anna Nagar, Chennai, Tamil Nadu',
    latitude: 13.0878,
    longitude: 80.2185,
  });

  const [stationLocation, setStationLocation] = useState({
    name: '108 Dispatch Station',
    display_name: 'Central Ambulance Station, Park Town, Chennai',
    latitude: 13.0850,
    longitude: 80.2100,
  });

  const [hospitalLocation, setHospitalLocation] = useState({
    name: 'Rajiv Gandhi General Hospital',
    display_name: 'EVR Periyar Salai, Park Town, Chennai',
    latitude: 13.0815,
    longitude: 80.2778,
  });

  // Stage state machine: 1 = Station -> Incident, 2 = Incident -> Hospital, 3 = Completed
  const [currentStage, setCurrentStage] = useState(1);
  const [stageStatusText, setStageStatusText] = useState('Stage 1: Dispatch to Incident Site');

  // Map selection mode: 'incident' | 'station' | 'hospital' | null
  const [activeMapSelectType, setActiveMapSelectType] = useState(null);

  // Routing & Tracking states
  const [loading, setLoading] = useState(false);
  const [loadingText, setLoadingText] = useState('');
  const [routeResult, setRouteResult] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);

  // Live Vehicle Tracking States
  const [vehiclePosition, setVehiclePosition] = useState(null);
  const [travelledPath, setTravelledPath] = useState([]);
  const [remainingPath, setRemainingPath] = useState([]);
  const [autoCenterVehicle, setAutoCenterVehicle] = useState(false);
  const [rerouteEvent, setRerouteEvent] = useState(null);

  const handleMapClick = async (lat, lng) => {
    if (!activeMapSelectType) return;
    try {
      const locationObj = await reverseGeocode(lat, lng);
      if (activeMapSelectType === 'incident') setIncidentLocation(locationObj);
      else if (activeMapSelectType === 'station') setStationLocation(locationObj);
      else if (activeMapSelectType === 'hospital') setHospitalLocation(locationObj);
    } catch (err) {
      console.error('Error reverse geocoding map click:', err);
    } finally {
      setActiveMapSelectType(null);
    }
  };

  const handleCalculateRoute = async () => {
    if (!incidentLocation || !stationLocation || !hospitalLocation) return;

    setLoading(true);
    setErrorMsg(null);
    setLoadingText('Reading traffic conditions & building OSM road graph...');

    try {
      setTimeout(() => setLoadingText('Predicting Stage 1: Station ➔ Incident travel time via XGBoost...'), 600);
      setTimeout(() => setLoadingText('Predicting Stage 2: Incident ➔ Hospital travel time via arrival-time A*...'), 1200);

      const res = await calculateEmergencyRoute({
        incident: incidentLocation,
        station: stationLocation,
        hospital: hospitalLocation,
        departureTime: '08:00',
        vehicleType: 'Ambulance',
      });

      setRouteResult(res);
      // Initialize vehicle starting position at station
      setVehiclePosition({
        latitude: stationLocation.latitude,
        longitude: stationLocation.longitude,
        speed: 0,
        heading: 45,
        accuracy: 5.0,
      });
      setCurrentStage(1);
      setStageStatusText('Stage 1: Transporting to Incident Site');
    } catch (err) {
      console.error('Routing calculation error:', err);
      setErrorMsg(err.message || 'Failed to calculate predictive route');
    } finally {
      setLoading(false);
      setLoadingText('');
    }
  };

  // Live Location Update callback from LiveTrackingControls
  const handleLocationUpdate = (data) => {
    const { latitude, longitude, speed, heading, accuracy, backendRes } = data;

    setVehiclePosition({ latitude, longitude, speed, heading, accuracy });

    if (backendRes) {
      if (backendRes.travelled_coordinates && backendRes.travelled_coordinates.length > 0) {
        setTravelledPath((prev) => [...prev, [latitude, longitude]]);
      }
      if (backendRes.remaining_coordinates && backendRes.remaining_coordinates.length > 0) {
        setRemainingPath(backendRes.remaining_coordinates);
      }

      // Check Stage Transition (within 30m)
      if (backendRes.stage_completed) {
        if (currentStage === 1) {
          setCurrentStage(2);
          setStageStatusText('Stage 1 Complete: Arrived at Incident Site! Now Stage 2: Transporting to Hospital Destination');
        } else if (currentStage === 2) {
          setCurrentStage(3);
          setStageStatusText('Emergency Journey Completed! Vehicle safely at Hospital.');
        }
      } else if (backendRes.stage_status) {
        setStageStatusText(backendRes.stage_status);
      }

      // Check Rerouting notification
      if (backendRes.rerouted) {
        setRerouteEvent({
          predicted_time_saved_minutes: backendRes.time_saved_minutes || 6.0,
          reason: backendRes.reroute_reason || 'Predicted congestion detected ahead.',
        });
      }
    }
  };

  const allLocationsSet = incidentLocation && stationLocation && hospitalLocation;
  const currentTargetDestination = currentStage === 1 ? incidentLocation : hospitalLocation;

  return (
    <div className="space-y-6">
      {/* Location Input Setup Panel */}
      <LocationInputGroup
        incidentLocation={incidentLocation}
        setIncidentLocation={setIncidentLocation}
        stationLocation={stationLocation}
        setStationLocation={setStationLocation}
        hospitalLocation={hospitalLocation}
        setHospitalLocation={setHospitalLocation}
        activeMapSelectType={activeMapSelectType}
        setActiveMapSelectType={setActiveMapSelectType}
      />

      {/* Action Button & Live Tracking Controls Bar */}
      <div className="space-y-4">
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4 glass-panel p-5 rounded-2xl border border-white/[0.08]">
          <div className="space-y-1">
            <div className="text-sm font-bold text-white flex items-center space-x-2">
              <span>Journey Phase:</span>
              <span className="font-mono text-cyan-400 font-extrabold uppercase">{stageStatusText}</span>
            </div>
            <p className="text-xs text-slate-400 font-mono">
              Station ➔ Incident ➔ Hospital sequence with real-time GPS watchPosition
            </p>
          </div>

          <button
            type="button"
            onClick={handleCalculateRoute}
            disabled={!allLocationsSet || loading}
            className="w-full sm:w-auto px-6 py-3 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-black text-xs uppercase tracking-wide flex items-center justify-center space-x-2.5 shadow-lg shadow-cyan-500/20 transition disabled:opacity-50"
          >
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>{loadingText || 'Calculating Route...'}</span>
              </>
            ) : (
              <>
                <Play className="w-4 h-4 fill-slate-950" />
                <span>Calculate Emergency Route</span>
              </>
            )}
          </button>
        </div>

        {/* Live GPS Tracking Controls Component */}
        <LiveTrackingControls
          onLocationUpdate={handleLocationUpdate}
          currentStage={currentStage}
          targetDestination={currentTargetDestination}
          autoCenterVehicle={autoCenterVehicle}
          setAutoCenterVehicle={setAutoCenterVehicle}
          activePath={
            currentStage === 1
              ? routeResult?.station_to_incident?.route_coordinates
              : routeResult?.incident_to_hospital?.route_coordinates
          }
        />
      </div>

      {/* Reroute Notification Banner */}
      {rerouteEvent && (
        <RerouteNotificationBanner
          event={rerouteEvent}
          onDismiss={() => setRerouteEvent(null)}
        />
      )}

      {/* Error Alert */}
      {errorMsg && (
        <div className="p-4 rounded-xl bg-rose-950/60 border border-rose-500/40 text-rose-300 text-xs font-mono flex items-center space-x-2">
          <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Two-Stage Route Results Metrics Cards */}
      {routeResult && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="glass-card p-4 rounded-2xl border border-cyan-500/40 bg-cyan-950/20 space-y-1.5 glow-cyan">
            <div className="text-xs font-mono font-bold uppercase text-cyan-400 flex items-center justify-between">
              <span>STAGE 1: STATION ➔ INCIDENT</span>
              <span className="text-[10px] bg-cyan-500/20 px-2 py-0.5 rounded-full border border-cyan-500/30">Cyan</span>
            </div>
            <div className="text-2xl font-black text-white font-mono">
              {routeResult.station_to_incident.eta_minutes} min
            </div>
            <div className="text-xs text-slate-300 flex justify-between font-mono">
              <span>Dist: {routeResult.station_to_incident.distance_km} km</span>
              <span>ETA: {routeResult.station_to_incident.arrival_time?.split('T')[1] || routeResult.station_to_incident.arrival_time}</span>
            </div>
          </div>

          <div className="glass-card p-4 rounded-2xl border border-emerald-500/40 bg-emerald-950/20 space-y-1.5 glow-emerald">
            <div className="text-xs font-mono font-bold uppercase text-emerald-400 flex items-center justify-between">
              <span>STAGE 2: INCIDENT ➔ HOSPITAL</span>
              <span className="text-[10px] bg-emerald-500/20 px-2 py-0.5 rounded-full border border-emerald-500/30">Emerald</span>
            </div>
            <div className="text-2xl font-black text-white font-mono">
              {routeResult.incident_to_hospital.eta_minutes} min
            </div>
            <div className="text-xs text-slate-300 flex justify-between font-mono">
              <span>Dist: {routeResult.incident_to_hospital.distance_km} km</span>
              <span>ETA: {routeResult.incident_to_hospital.arrival_time?.split('T')[1] || routeResult.incident_to_hospital.arrival_time}</span>
            </div>
          </div>

          <div className="glass-card p-4 rounded-2xl border border-sky-500/40 bg-sky-950/20 space-y-1.5">
            <div className="text-xs font-mono font-bold uppercase text-sky-400">TOTAL DISTANCE</div>
            <div className="text-2xl font-black text-sky-300 font-mono">
              {routeResult.total.distance_km} km
            </div>
            <div className="text-xs text-slate-400 font-mono">
              {routeResult.total.distance_meters} total meters
            </div>
          </div>

          <div className="glass-card p-4 rounded-2xl border border-amber-500/40 bg-amber-950/20 space-y-1.5">
            <div className="text-xs font-mono font-bold uppercase text-amber-400">TOTAL RESPONSE TIME</div>
            <div className="text-2xl font-black text-amber-300 font-mono">
              {routeResult.total.estimated_response_time_minutes} min
            </div>
            <div className="text-xs text-slate-400 font-mono">
              {routeResult.total.estimated_response_time_seconds} total seconds
            </div>
          </div>
        </div>
      )}

      {/* Map Header & Legend */}
      <div className="space-y-3">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center space-x-2">
            <h3 className="text-base font-black text-white tracking-tight">Emergency Vehicle Live Operations Map</h3>
            {vehiclePosition && (
              <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 text-xs font-mono font-semibold flex items-center space-x-1 animate-pulse">
                <CheckCircle2 className="w-3.5 h-3.5" />
                <span>Live GPS Active</span>
              </span>
            )}
          </div>
          <MapLegend />
        </div>

        {/* Dynamic Leaflet Map with Moving Vehicle Marker */}
        <EmergencyMap
          incidentLocation={incidentLocation}
          stationLocation={stationLocation}
          hospitalLocation={hospitalLocation}
          stage1Path={routeResult?.station_to_incident?.route_coordinates}
          stage2Path={routeResult?.incident_to_hospital?.route_coordinates}
          travelledPath={travelledPath}
          remainingPath={remainingPath}
          vehiclePosition={vehiclePosition}
          vehicleHeading={vehiclePosition?.heading || 0}
          autoCenterVehicle={autoCenterVehicle}
          activeMapSelectType={activeMapSelectType}
          onMapClick={handleMapClick}
          height="h-[540px]"
        />
      </div>
    </div>
  );
}

