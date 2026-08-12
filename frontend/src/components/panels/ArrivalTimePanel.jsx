import React from 'react';
import { Clock, MapPin, CheckCircle2, ChevronRight } from 'lucide-react';

export default function ArrivalTimePanel({ arrivalSequence }) {
  if (!arrivalSequence || arrivalSequence.length === 0) return null;

  return (
    <div className="glass-panel p-6 rounded-2xl space-y-5 border border-white/[0.08]">
      <div className="flex items-center space-x-3 border-b border-white/[0.08] pb-3.5">
        <div className="p-2.5 rounded-xl bg-cyan-500/10 text-cyan-400 border border-cyan-500/30 glow-cyan">
          <Clock className="w-5 h-5" />
        </div>
        <div>
          <h3 className="text-base font-black text-white tracking-tight">Segment Arrival Timeline</h3>
          <p className="text-xs text-slate-400 font-mono">Arrival-time-aware predictive edge entry schedule</p>
        </div>
      </div>

      <div className="relative pl-6 space-y-4 border-l-2 border-slate-800">
        {/* Departure Point */}
        <div className="relative flex items-start space-x-3">
          <div className="absolute -left-[31px] top-1.5 w-3.5 h-3.5 rounded-full bg-cyan-400 border-4 border-slate-950 shadow-sm shadow-cyan-400" />
          <div className="glass-card px-4 py-2 rounded-xl border border-cyan-500/40 font-mono text-xs font-bold text-cyan-300">
            08:00 AM — Departure Station
          </div>
        </div>

        {/* Dynamic Road Segments */}
        {arrivalSequence.map((item, idx) => {
          const entryStr = item.projectedArrival || item.departureTime || `08:0${(idx + 1) * 4}`;
          const segTimeStr = item.entryTimeFormatted || entryStr.split('T')[1] || entryStr;

          return (
            <div key={idx} className="relative flex items-start space-x-3">
              <div className="absolute -left-[31px] top-2 w-3.5 h-3.5 rounded-full bg-emerald-400 border-4 border-slate-950 shadow-sm shadow-emerald-400" />
              <div className="glass-card p-4 rounded-xl border border-white/[0.06] w-full flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:border-emerald-500/30 transition">
                <div className="space-y-1">
                  <div className="text-sm font-bold text-white flex items-center space-x-2">
                    <span className="text-emerald-400 font-mono font-extrabold">{segTimeStr.slice(0, 5)}</span>
                    <span className="text-slate-600">—</span>
                    <span>{item.segmentName || `Road Segment ${String.fromCharCode(65 + idx)}`}</span>
                  </div>
                  <div className="text-xs text-slate-400 font-mono">
                    Segment ETA: <span className="text-emerald-300 font-bold">{item.travelTimeMin || Math.round(item.travelTimeSec / 60) || 2} min</span>
                  </div>
                </div>
                <div className="flex items-center space-x-2 text-xs font-mono">
                  <span className="px-2.5 py-1 rounded-lg bg-slate-900 border border-white/[0.08] text-slate-300">
                    {item.distanceKm || '1.2'} km
                  </span>
                  <span className="px-2.5 py-1 rounded-lg bg-emerald-950/60 border border-emerald-500/30 text-emerald-300 font-bold">
                    {item.projectedSpeedKmh || '45'} km/h
                  </span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

