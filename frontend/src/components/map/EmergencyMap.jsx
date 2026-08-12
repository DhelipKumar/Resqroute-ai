import React, { useEffect } from 'react';
import { MapContainer, TileLayer, Polyline, Marker, Popup, useMap, useMapEvents } from 'react-leaflet';
import { createCustomMarkerIcon, createMovingVehicleIcon } from './CustomMapMarkers';

// Sub-component to handle map click events for "Choose on Map" mode
function MapClickHandler({ activeMapSelectType, onMapClick }) {
  useMapEvents({
    click: (e) => {
      if (activeMapSelectType) {
        onMapClick(e.latlng.lat, e.latlng.lng);
      }
    },
  });
  return null;
}

// Sub-component to automatically fit map bounds or auto-center on moving vehicle
function MapBoundsFitter({ locations, stage1Path, stage2Path, vehiclePosition, autoCenterVehicle }) {
  const map = useMap();

  useEffect(() => {
    if (autoCenterVehicle && vehiclePosition && vehiclePosition.latitude && vehiclePosition.longitude) {
      map.panTo([vehiclePosition.latitude, vehiclePosition.longitude], { animate: true, duration: 0.5 });
      return;
    }

    let validCoords = locations
      .filter((loc) => loc && loc.latitude && loc.longitude)
      .map((loc) => [loc.latitude, loc.longitude]);

    if (stage1Path && stage1Path.length > 0) {
      validCoords = validCoords.concat(stage1Path);
    }
    if (stage2Path && stage2Path.length > 0) {
      validCoords = validCoords.concat(stage2Path);
    }

    if (validCoords.length === 1) {
      map.setView(validCoords[0], 14, { animate: true });
    } else if (validCoords.length > 1) {
      map.fitBounds(validCoords, { padding: [50, 50], animate: true });
    }
  }, [locations, stage1Path, stage2Path, vehiclePosition, autoCenterVehicle, map]);

  return null;
}

export default function EmergencyMap({
  incidentLocation,
  stationLocation,
  hospitalLocation,
  stage1Path,
  stage2Path,
  travelledPath,
  remainingPath,
  vehiclePosition,
  vehicleHeading = 0,
  autoCenterVehicle = false,
  activeMapSelectType,
  onMapClick,
  height = 'h-[460px]',
}) {
  // Default map center (Chennai prototype corridor)
  const defaultCenter = [13.0827, 80.2707];
  const allActiveLocations = [incidentLocation, stationLocation, hospitalLocation].filter(Boolean);

  return (
    <div className={`relative ${height} w-full rounded-2xl overflow-hidden border border-white/[0.08] shadow-2xl bg-slate-950/90 backdrop-blur-xl`}>
      {/* Map Selection Mode Active Banner */}
      {activeMapSelectType && (
        <div className="absolute top-4 left-1/2 -translate-x-1/2 z-[1000] px-5 py-2.5 rounded-2xl bg-rose-950/90 border border-rose-500 text-rose-300 text-xs font-mono font-bold shadow-2xl flex items-center space-x-2.5 animate-bounce backdrop-blur-xl">
          <span className="w-2.5 h-2.5 rounded-full bg-rose-500 animate-ping" />
          <span>Click map coordinates for {activeMapSelectType.toUpperCase()} location</span>
        </div>
      )}

      <MapContainer
        center={defaultCenter}
        zoom={13}
        scrollWheelZoom={true}
        className="w-full h-full z-0"
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
        />

        {/* Map Click Handler */}
        <MapClickHandler
          activeMapSelectType={activeMapSelectType}
          onMapClick={onMapClick}
        />

        {/* Automatic Bounds Fitter & Vehicle Auto-Center */}
        <MapBoundsFitter
          locations={allActiveLocations}
          stage1Path={stage1Path}
          stage2Path={stage2Path}
          vehiclePosition={vehiclePosition}
          autoCenterVehicle={autoCenterVehicle}
        />

        {/* 🚨 1. Incident Location Marker */}
        {incidentLocation && incidentLocation.latitude && (
          <Marker
            position={[incidentLocation.latitude, incidentLocation.longitude]}
            icon={createCustomMarkerIcon('incident')}
          >
            <Popup className="custom-leaflet-popup">
              <div className="p-1 space-y-1 font-sans">
                <div className="text-[11px] font-bold text-rose-400 font-mono uppercase">🚨 Incident Location</div>
                <div className="text-xs font-black text-slate-100">{incidentLocation.name}</div>
                <div className="text-[11px] text-slate-400">{incidentLocation.display_name}</div>
              </div>
            </Popup>
          </Marker>
        )}

        {/* 🚑 2. Ambulance Station Marker */}
        {stationLocation && stationLocation.latitude && (
          <Marker
            position={[stationLocation.latitude, stationLocation.longitude]}
            icon={createCustomMarkerIcon('station')}
          >
            <Popup className="custom-leaflet-popup">
              <div className="p-1 space-y-1 font-sans">
                <div className="text-[11px] font-bold text-cyan-400 font-mono uppercase">🚑 Dispatch Station</div>
                <div className="text-xs font-black text-slate-100">{stationLocation.name}</div>
                <div className="text-[11px] text-slate-400">{stationLocation.display_name}</div>
              </div>
            </Popup>
          </Marker>
        )}

        {/* 🏥 3. Hospital Destination Marker */}
        {hospitalLocation && hospitalLocation.latitude && (
          <Marker
            position={[hospitalLocation.latitude, hospitalLocation.longitude]}
            icon={createCustomMarkerIcon('hospital')}
          >
            <Popup className="custom-leaflet-popup">
              <div className="p-1 space-y-1 font-sans">
                <div className="text-[11px] font-bold text-emerald-400 font-mono uppercase">🏥 Hospital Destination</div>
                <div className="text-xs font-black text-slate-100">{hospitalLocation.name}</div>
                <div className="text-[11px] text-slate-400">{hospitalLocation.display_name}</div>
              </div>
            </Popup>
          </Marker>
        )}

        {/* 🚑 4. MOVING VEHICLE MARKER */}
        {vehiclePosition && vehiclePosition.latitude && (
          <Marker
            position={[vehiclePosition.latitude, vehiclePosition.longitude]}
            icon={createMovingVehicleIcon(vehicleHeading)}
          >
            <Popup className="custom-leaflet-popup">
              <div className="p-1 space-y-1 font-sans">
                <div className="text-[11px] font-bold text-cyan-400 font-mono uppercase">🚑 Emergency Unit Telemetry</div>
                <div className="text-xs font-mono text-slate-200">Speed: {vehiclePosition.speed || 40} km/h</div>
                <div className="text-xs font-mono text-slate-400">GPS Accuracy: ± {vehiclePosition.accuracy || 5} m</div>
              </div>
            </Popup>
          </Marker>
        )}

        {/* 🔘 Travelled Path (Dimmed Polyline) */}
        {travelledPath && travelledPath.length > 0 && (
          <Polyline
            positions={travelledPath}
            pathOptions={{ color: '#475569', weight: 4, opacity: 0.6, dashArray: '6, 6' }}
          />
        )}

        {/* 🔷 Remaining Path (Active Glowing Polyline) */}
        {remainingPath && remainingPath.length > 0 && (
          <Polyline
            positions={remainingPath}
            pathOptions={{ color: '#06b6d4', weight: 6, opacity: 0.95 }}
          />
        )}

        {/* Standard Stage 1 & Stage 2 Polylines */}
        {stage1Path && stage1Path.length > 0 && (!remainingPath || remainingPath.length === 0) && (
          <Polyline
            positions={stage1Path}
            pathOptions={{ color: '#06b6d4', weight: 6, opacity: 0.95 }}
          />
        )}

        {stage2Path && stage2Path.length > 0 && (!remainingPath || remainingPath.length === 0) && (
          <Polyline
            positions={stage2Path}
            pathOptions={{ color: '#10b981', weight: 6, opacity: 0.95, dashArray: '10, 6' }}
          />
        )}
      </MapContainer>
    </div>
  );
}

