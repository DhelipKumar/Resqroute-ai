import React, { useState, useEffect, useRef } from 'react';
import { Navigation, Play, Square, AlertCircle, Compass, Gauge, Radio, CheckCircle2 } from 'lucide-react';
import { postVehicleLocation } from '../../services/api';

export default function LiveTrackingControls({
  onLocationUpdate,
  currentStage = 1,
  targetDestination,
  autoCenterVehicle,
  setAutoCenterVehicle,
  activePath = [],
}) {
  const [isTracking, setIsTracking] = useState(false);
  const [isSimulating, setIsSimulating] = useState(false);
  const [telemetry, setTelemetry] = useState(null);
  const [errorMsg, setErrorMsg] = useState(null);
  const watchIdRef = useRef(null);
  const simIntervalRef = useRef(null);
  const activePathRef = useRef(activePath);

  useEffect(() => {
    activePathRef.current = activePath;
  }, [activePath]);

  // Stop tracking on unmount
  useEffect(() => {
    return () => {
      stopTracking();
      stopSimulation();
    };
  }, []);

  // Real device Geolocation API: watchPosition
  const startRealTracking = () => {
    setErrorMsg(null);
    stopSimulation();

    if (!navigator.geolocation) {
      setErrorMsg('Browser Geolocation API is not supported by your browser.');
      return;
    }

    setIsTracking(true);

    watchIdRef.current = navigator.geolocation.watchPosition(
      async (pos) => {
        const { latitude, longitude, speed, heading, accuracy } = pos.coords;
        const currentSpeedKmh = speed ? Math.round(speed * 3.6) : 38;
        const currentHeading = heading || 45;

        const updateObj = {
          latitude,
          longitude,
          speed: currentSpeedKmh,
          heading: currentHeading,
          accuracy: accuracy ? Math.round(accuracy * 10) / 10 : 5.0,
          timestamp: new Date().toISOString(),
          stage: currentStage,
          target_destination: targetDestination,
        };

        setTelemetry(updateObj);

        try {
          const backendRes = await postVehicleLocation(updateObj);
          if (onLocationUpdate) {
            onLocationUpdate({ ...updateObj, backendRes });
          }
        } catch (err) {
          console.error('Vehicle location backend update error:', err);
        }
      },
      (err) => {
        setIsTracking(false);
        if (err.code === err.PERMISSION_DENIED) {
          setErrorMsg('GPS permission denied by user.');
        } else if (err.code === err.POSITION_UNAVAILABLE) {
          setErrorMsg('GPS position unavailable.');
        } else if (err.code === err.TIMEOUT) {
          setErrorMsg('GPS request timed out.');
        } else {
          setErrorMsg(err.message || 'Tracking error occurred.');
        }
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 0 }
    );
  };

  const stopTracking = () => {
    if (watchIdRef.current !== null) {
      navigator.geolocation.clearWatch(watchIdRef.current);
      watchIdRef.current = null;
    }
    setIsTracking(false);
  };

  // Simulated GPS Movement along exact OpenStreetMap road polyline
  const startSimulation = () => {
    stopTracking();
    setErrorMsg(null);
    setIsSimulating(true);

    const pathPoints = activePathRef.current && activePathRef.current.length > 0 ? activePathRef.current : null;

    let pathIndex = 0;
    let lat = pathPoints ? pathPoints[0][0] : 13.0850;
    let lon = pathPoints ? pathPoints[0][1] : 80.2100;
    let stepCount = 0;

    // Calculate step size so vehicle completes full route in ~30-40 seconds
    const totalPoints = pathPoints ? pathPoints.length : 20;
    const stride = Math.max(1, Math.floor(totalPoints / 35));

    simIntervalRef.current = setInterval(async () => {
      stepCount += 1;
      let heading = 45;

      if (pathPoints && pathPoints.length > 0) {
        if (pathIndex >= pathPoints.length) {
          pathIndex = pathPoints.length - 1;
        }
        const curr = pathPoints[pathIndex];
        lat = curr[0];
        lon = curr[1];

        if (pathIndex < pathPoints.length - 1) {
          const next = pathPoints[Math.min(pathIndex + stride, pathPoints.length - 1)];
          const dLat = next[0] - curr[0];
          const dLon = next[1] - curr[1];
          heading = Math.round((Math.atan2(dLon, dLat) * 180) / Math.PI);
          if (heading < 0) heading += 360;
        }
        pathIndex = Math.min(pathIndex + stride, pathPoints.length - 1);
      } else {
        const targetLat = targetDestination?.latitude || (currentStage === 1 ? 13.0878 : 13.0815);
        const targetLon = targetDestination?.longitude || (currentStage === 1 ? 80.2185 : 80.2778);
        lat += (targetLat - lat) * 0.15;
        lon += (targetLon - lon) * 0.15;
      }

      const updateObj = {
        latitude: lat,
        longitude: lon,
        speed: 42 + (stepCount % 7),
        heading: heading,
        accuracy: 4.5,
        timestamp: new Date().toISOString(),
        stage: currentStage,
        target_destination: targetDestination,
      };

      setTelemetry(updateObj);

      try {
        const backendRes = await postVehicleLocation(updateObj);
        if (onLocationUpdate) {
          onLocationUpdate({ ...updateObj, backendRes });
        }
      } catch (err) {
        console.error('Simulated location update error:', err);
      }
    }, 1200);
  };

  const stopSimulation = () => {
    if (simIntervalRef.current) {
      clearInterval(simIntervalRef.current);
      simIntervalRef.current = null;
    }
    setIsSimulating(false);
  };

  return (
    <div className="glass-panel p-6 rounded-2xl border border-white/[0.08] space-y-4 shadow-xl">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-white/[0.08] pb-3.5">
        <div className="flex items-center space-x-3">
          <div className={`p-2.5 rounded-xl border ${isTracking || isSimulating ? 'bg-cyan-500/20 text-cyan-300 border-cyan-500/40 glow-cyan animate-pulse' : 'bg-slate-900 text-slate-400 border-white/[0.08]'}`}>
            <Radio className="w-5 h-5" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <h3 className="text-base font-black text-white tracking-tight">Live Vehicle Tracking</h3>
              <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-mono font-bold uppercase border ${
                isTracking || isSimulating
                  ? 'bg-emerald-950/80 border-emerald-500/40 text-emerald-300'
                  : 'bg-slate-900 border-white/[0.08] text-slate-400'
              }`}>
                {isTracking ? 'GPS: ACTIVE' : isSimulating ? 'SIM: RUNNING' : 'INACTIVE'}
              </span>
            </div>
            <p className="text-xs text-slate-400 font-mono">Continuous telemetry stream via watchPosition API or route simulator</p>
          </div>
        </div>

        {/* Tracking Action Buttons */}
        <div className="flex items-center space-x-2">
          {!isTracking && !isSimulating ? (
            <>
              <button
                type="button"
                onClick={startRealTracking}
                className="px-4 py-2 rounded-xl bg-gradient-to-r from-cyan-500 to-blue-600 hover:from-cyan-400 hover:to-blue-500 text-slate-950 font-black text-xs flex items-center space-x-1.5 transition shadow-lg shadow-cyan-500/20"
              >
                <Play className="w-3.5 h-3.5 fill-slate-950" />
                <span>Start Live Tracking</span>
              </button>

              <button
                type="button"
                onClick={startSimulation}
                className="px-3.5 py-2 rounded-xl bg-slate-900 hover:bg-slate-800 border border-white/[0.08] text-slate-300 font-mono text-xs font-semibold transition"
                title="Simulate vehicle movement for desktop testing"
              >
                <span>Simulate GPS</span>
              </button>
            </>
          ) : (
            <button
              type="button"
              onClick={() => { stopTracking(); stopSimulation(); }}
              className="px-4 py-2 rounded-xl bg-rose-500/20 hover:bg-rose-500/30 border border-rose-500/40 text-rose-300 font-black text-xs flex items-center space-x-1.5 transition glow-rose"
            >
              <Square className="w-3.5 h-3.5 fill-rose-300" />
              <span>Stop Tracking</span>
            </button>
          )}

          {/* Auto-Center Toggle */}
          <button
            type="button"
            onClick={() => setAutoCenterVehicle(!autoCenterVehicle)}
            className={`px-3 py-2 rounded-xl border text-xs font-mono transition ${
              autoCenterVehicle
                ? 'bg-cyan-950/80 border-cyan-500/50 text-cyan-300'
                : 'bg-slate-900 border-white/[0.08] text-slate-400'
            }`}
            title="Automatically center map viewport on moving vehicle marker"
          >
            <span>{autoCenterVehicle ? 'Auto-Center: ON' : 'Auto-Center: OFF'}</span>
          </button>
        </div>
      </div>

      {/* Error Alert */}
      {errorMsg && (
        <div className="p-3 rounded-xl bg-rose-950/60 border border-rose-500/40 text-rose-300 text-xs font-mono flex items-center space-x-2">
          <AlertCircle className="w-4 h-4 text-rose-400 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Real-time Telemetry Metrics Bar */}
      {telemetry && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-mono">
          <div className="bg-slate-950/80 p-3 rounded-xl border border-white/[0.06] space-y-1">
            <span className="text-slate-500 text-[10px] font-bold">GPS ACCURACY</span>
            <div className="text-white font-black text-sm flex items-center space-x-1.5">
              <Compass className="w-4 h-4 text-cyan-400" />
              <span>± {telemetry.accuracy} m</span>
            </div>
          </div>

          <div className="bg-slate-950/80 p-3 rounded-xl border border-white/[0.06] space-y-1">
            <span className="text-slate-500 text-[10px] font-bold">CURRENT SPEED</span>
            <div className="text-white font-black text-sm flex items-center space-x-1.5">
              <Gauge className="w-4 h-4 text-emerald-400" />
              <span>{telemetry.speed} km/h</span>
            </div>
          </div>

          <div className="bg-slate-950/80 p-3 rounded-xl border border-white/[0.06] space-y-1">
            <span className="text-slate-500 text-[10px] font-bold">HEADING</span>
            <div className="text-white font-black text-sm truncate">
              {Math.round(telemetry.heading)}° N
            </div>
          </div>

          <div className="bg-slate-950/80 p-3 rounded-xl border border-white/[0.06] space-y-1">
            <span className="text-slate-500 text-[10px] font-bold">LAST TELEMETRY</span>
            <div className="text-cyan-300 font-black text-sm truncate">
              {telemetry.timestamp.split('T')[1]?.split('.')[0] || telemetry.timestamp}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

