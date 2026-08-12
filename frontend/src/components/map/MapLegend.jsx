import React from 'react';

export default function MapLegend() {
  return (
    <div className="flex flex-wrap items-center gap-3.5 bg-slate-900/80 backdrop-blur-xl p-3 rounded-2xl border border-white/[0.08] text-xs font-mono select-none">
      <div className="flex items-center space-x-2">
        <span className="w-5 h-1.5 rounded-full bg-cyan-400 shadow-sm shadow-cyan-400"></span>
        <span className="text-slate-200 font-semibold">ResQRoute AI (Predictive)</span>
      </div>
      <div className="flex items-center space-x-2">
        <span className="w-5 h-1.5 rounded-full bg-rose-500 border border-dashed border-rose-300"></span>
        <span className="text-slate-400 font-medium">Static Shortest Route</span>
      </div>
      <div className="flex items-center space-x-2">
        <span className="w-2.5 h-2.5 rounded-full bg-emerald-400"></span>
        <span className="text-slate-400">Clear (&gt;45 km/h)</span>
      </div>
      <div className="flex items-center space-x-2">
        <span className="w-2.5 h-2.5 rounded-full bg-amber-400"></span>
        <span className="text-slate-400">Moderate Flow</span>
      </div>
      <div className="flex items-center space-x-2">
        <span className="w-2.5 h-2.5 rounded-full bg-rose-500"></span>
        <span className="text-slate-400">Congestion Surge</span>
      </div>
    </div>
  );
}

