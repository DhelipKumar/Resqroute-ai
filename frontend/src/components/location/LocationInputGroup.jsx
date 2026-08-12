import React, { useState } from 'react';
import { Navigation, Compass, AlertCircle, CheckCircle2, ShieldAlert } from 'lucide-react';
import LocationSearch from './LocationSearch';
import { reverseGeocode } from '../../services/geocodingService';

export default function LocationInputGroup({
  incidentLocation,
  setIncidentLocation,
  stationLocation,
  setStationLocation,
  hospitalLocation,
  setHospitalLocation,
  activeMapSelectType,
  setActiveMapSelectType,
}) {
  const [geoLoading, setGeoLoading] = useState(false);
  const [geoError, setGeoError] = useState(null);

  // Browser Geolocation API ("Use My Current Location")
  const handleUseCurrentLocation = () => {
    setGeoError(null);

    if (!navigator.geolocation) {
      setGeoError('Browser Geolocation API is not supported by your browser.');
      return;
    }

    setGeoLoading(true);

    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          const { latitude, longitude } = pos.coords;
          const location = await reverseGeocode(latitude, longitude);
          setIncidentLocation({
            name: location.name || 'My Current Location',
            display_name: location.display_name,
            latitude: latitude,
            longitude: longitude,
          });
        } catch (err) {
          console.error('Reverse geocode error for current position:', err);
          setGeoError('Failed to reverse geocode current GPS location.');
        } finally {
          setGeoLoading(false);
        }
      },
      (err) => {
        setGeoLoading(false);
        if (err.code === err.PERMISSION_DENIED) {
          setGeoError('Geolocation permission denied by user.');
        } else if (err.code === err.POSITION_UNAVAILABLE) {
          setGeoError('GPS position unavailable.');
        } else if (err.code === err.TIMEOUT) {
          setGeoError('GPS location request timed out.');
        } else {
          setGeoError(err.message || 'Geolocation error occurred.');
        }
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  };

  const toggleMapSelect = (type) => {
    if (activeMapSelectType === type) {
      setActiveMapSelectType(null);
    } else {
      setActiveMapSelectType(type);
    }
  };

  return (
    <div className="glass-panel p-6 rounded-2xl border border-white/[0.08] space-y-5 relative z-30 shadow-2xl">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-white/[0.08] pb-4">
        <div className="flex items-center space-x-3">
          <div className="p-2.5 rounded-xl bg-rose-500/10 text-rose-400 border border-rose-500/30 glow-rose">
            <Compass className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-base font-black text-white tracking-tight">Emergency Corridor Dispatch Setup</h3>
            <p className="text-xs text-slate-400 font-mono">Search locations, use live GPS, or select directly on map</p>
          </div>
        </div>

        {/* Use My Current Location Button */}
        <button
          type="button"
          onClick={handleUseCurrentLocation}
          disabled={geoLoading}
          className="px-4 py-2 rounded-xl bg-slate-900/90 hover:bg-slate-800 border border-cyan-500/40 text-cyan-300 text-xs font-mono font-semibold flex items-center space-x-2 transition-all shadow-md shadow-cyan-500/5 disabled:opacity-50"
        >
          <Navigation className={`w-3.5 h-3.5 text-cyan-400 ${geoLoading ? 'animate-spin' : ''}`} />
          <span>{geoLoading ? 'Acquiring GPS...' : 'Use My Current Location'}</span>
        </button>
      </div>

      {/* Geolocation Error Alert */}
      {geoError && (
        <div className="p-3 rounded-xl bg-rose-950/60 border border-rose-500/40 text-rose-300 text-xs font-mono flex items-center space-x-2">
          <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
          <span>{geoError}</span>
        </div>
      )}

      {/* 3 Location Search Inputs */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {/* 1. Incident Location Input */}
        <LocationSearch
          label="1. Incident Site"
          placeholder="Search incident site..."
          value={incidentLocation}
          onSelectLocation={(loc) => setIncidentLocation(loc)}
          onClearLocation={() => setIncidentLocation(null)}
          isMapSelectActive={activeMapSelectType === 'incident'}
          onToggleMapSelect={() => toggleMapSelect('incident')}
          accentColor="rose"
        />

        {/* 2. Ambulance Station Input */}
        <LocationSearch
          label="2. Dispatch Station"
          placeholder="Search depot or station..."
          value={stationLocation}
          onSelectLocation={(loc) => setStationLocation(loc)}
          onClearLocation={() => setStationLocation(null)}
          isMapSelectActive={activeMapSelectType === 'station'}
          onToggleMapSelect={() => toggleMapSelect('station')}
          accentColor="cyan"
        />

        {/* 3. Hospital Destination Input */}
        <LocationSearch
          label="3. Hospital Destination"
          placeholder="Search hospital..."
          value={hospitalLocation}
          onSelectLocation={(loc) => setHospitalLocation(loc)}
          onClearLocation={() => setHospitalLocation(null)}
          isMapSelectActive={activeMapSelectType === 'hospital'}
          onToggleMapSelect={() => toggleMapSelect('hospital')}
          accentColor="emerald"
        />
      </div>
    </div>
  );
}

