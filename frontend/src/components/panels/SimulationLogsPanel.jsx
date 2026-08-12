import React from 'react';
import { Terminal, Activity, ShieldAlert, CheckCircle2 } from 'lucide-react';

export default function SimulationLogsPanel({ logs }) {
  if (!logs || logs.length === 0) return null;

  return (
    <div className="glass-panel p-6 rounded-2xl border border-white/[0.08] space-y-4">
      <div className="flex items-center justify-between border-b border-white/[0.08] pb-3.5">
        <div className="flex items-center space-x-3">
          <div className="p-2 rounded-xl bg-cyan-500/10 text-cyan-400 border border-cyan-500/30">
            <Terminal className="w-4 h-4" />
          </div>
          <div>
            <h4 className="text-sm font-black text-white tracking-tight">SUMO TraCI Live Event Console</h4>
            <p className="text-[11px] text-slate-400 font-mono">Micro-simulation timestep events and telemetry logs</p>
          </div>
        </div>
        <span className="px-2.5 py-1 rounded-full bg-slate-900 border border-white/[0.08] text-[10px] font-mono text-cyan-400">
          {logs.length} Log Entries
        </span>
      </div>

      <div className="bg-slate-950/90 p-4 rounded-xl border border-white/[0.06] font-mono text-xs text-slate-300 space-y-2.5 max-h-60 overflow-y-auto shadow-inner">
        {logs.map((log, idx) => (
          <div key={idx} className="flex items-start space-x-2.5 hover:bg-white/[0.02] p-1 rounded transition">
            <span className="text-slate-500 font-semibold text-[11px] shrink-0">{log.timestamp}</span>
            <span className={`px-1.5 py-0.2 rounded text-[10px] font-bold ${
              log.type === 'error'
                ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30'
                : log.type === 'warning'
                ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30'
                : 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
            }`}>
              [{log.tag}]
            </span>
            <span className="text-slate-200 font-sans text-xs leading-relaxed">{log.message}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

