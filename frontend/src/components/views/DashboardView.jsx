import React, { useState } from 'react';
import { Activity, Clock, Navigation, ShieldAlert, RefreshCw, Radio } from 'lucide-react';
import EmergencyMap from '../map/EmergencyMap';
import MapLegend from '../map/MapLegend';
import LocationInputGroup from '../location/LocationInputGroup';
import RerouteNotificationBanner from '../panels/RerouteNotificationBanner';
import { reverseGeocode } from '../../services/geocodingService';

export default function DashboardView() {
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

  const [activeMapSelectType, setActiveMapSelectType] = useState(null);
  const [rerouteEvent, setRerouteEvent] = useState({
    predicted_time_saved_minutes: 6.0,
    reason: 'Dynamic arrival-time prediction bypassed a newly forming bottleneck on Segment SEG_102.',
  });

  const handleMapClick = async (lat, lng) => {
    if (!activeMapSelectType) return;
    try {
      const locationObj = await reverseGeocode(lat, lng);
      if (activeMapSelectType === 'incident') setIncidentLocation(locationObj);
      else if (activeMapSelectType === 'station') setStationLocation(locationObj);
      else if (activeMapSelectType === 'hospital') setHospitalLocation(locationObj);
    } catch (err) {
      console.error('Error reverse geocoding:', err);
    } finally {
      setActiveMapSelectType(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* Location Setup Panel */}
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

      {/* Top 5 KPI Metrics Bar */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <div className="glass-card p-4 rounded-2xl border border-rose-500/30 glow-rose flex items-center justify-between">
          <div className="space-y-1">
            <span className="text-[10px] text-slate-400 font-mono font-bold uppercase tracking-wider">EMERGENCY STATUS</span>
            <div className="text-sm font-black text-rose-400 flex items-center space-x-1.5">
              <span className="w-2 h-2 rounded-full bg-rose-500 animate-ping" />
              <span>Active Dispatch</span>
            </div>
            <p className="text-[10px] text-slate-400 font-mono">ALS Unit #104</p>
          </div>
          <div className="p-3 rounded-xl bg-rose-500/10 text-rose-400 border border-rose-500/20">
            <ShieldAlert className="w-5 h-5" />
          </div>
        </div>

        <div className="glass-card p-4 rounded-2xl border border-emerald-500/30 glow-emerald flex items-center justify-between">
          <div className="space-y-1">
            <span className="text-[10px] text-slate-400 font-mono font-bold uppercase tracking-wider">PREDICTED ETA</span>
            <div className="text-2xl font-black text-emerald-400 font-mono">14 min</div>
            <p className="text-[10px] text-slate-400 font-mono">Dep: 08:00 AM</p>
          </div>
          <div className="p-3 rounded-xl bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
            <Clock className="w-5 h-5" />
          </div>
        </div>

        <div className="glass-card p-4 rounded-2xl border border-cyan-500/30 glow-cyan flex items-center justify-between">
          <div className="space-y-1">
            <span className="text-[10px] text-slate-400 font-mono font-bold uppercase tracking-wider">ROUTE DISTANCE</span>
            <div className="text-2xl font-black text-cyan-300 font-mono">8.4 km</div>
            <p className="text-[10px] text-slate-400 font-mono">4 Segments</p>
          </div>
          <div className="p-3 rounded-xl bg-cyan-500/10 text-cyan-400 border border-cyan-500/20">
            <Navigation className="w-5 h-5" />
          </div>
        </div>

        <div className="glass-card p-4 rounded-2xl border border-amber-500/30 flex items-center justify-between">
          <div className="space-y-1">
            <span className="text-[10px] text-slate-400 font-mono font-bold uppercase tracking-wider">TRAFFIC STATUS</span>
            <div className="text-sm font-black text-amber-400 truncate">Predictive Clear</div>
            <p className="text-[10px] text-slate-400 font-mono">Congestion Avoided</p>
          </div>
          <div className="p-3 rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/20">
            <Activity className="w-5 h-5" />
          </div>
        </div>

        <div className="glass-card p-4 rounded-2xl border border-purple-500/30 flex items-center justify-between">
          <div className="space-y-1">
            <span className="text-[10px] text-slate-400 font-mono font-bold uppercase tracking-wider">REROUTES SAVED</span>
            <div className="text-2xl font-black text-purple-300 font-mono">6.0 m</div>
            <p className="text-[10px] text-slate-400 font-mono">1 Dynamic Reroute</p>
          </div>
          <div className="p-3 rounded-xl bg-purple-500/10 text-purple-400 border border-purple-500/20">
            <RefreshCw className="w-5 h-5" />
          </div>
        </div>
      </div>

      {/* Reroute Notification Banner */}
      {rerouteEvent && (
        <RerouteNotificationBanner
          event={rerouteEvent}
          onDismiss={() => setRerouteEvent(null)}
        />
      )}

      {/* Operations Map Header & Component */}
      <div className="space-y-3.5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center space-x-3">
            <h3 className="text-base font-black text-white tracking-tight">Live Operations Map</h3>
            <span className="px-2.5 py-0.5 rounded-full bg-cyan-500/15 text-cyan-400 border border-cyan-500/30 text-xs font-mono">
              OpenStreetMap CartoDB
            </span>
          </div>
          <MapLegend />
        </div>

        <EmergencyMap
          incidentLocation={incidentLocation}
          stationLocation={stationLocation}
          hospitalLocation={hospitalLocation}
          activeMapSelectType={activeMapSelectType}
          onMapClick={handleMapClick}
          height="h-[540px]"
        />
      </div>
    </div>
  );
}

