import React from 'react';
import { AlertTriangle, ShieldCheck, X, ArrowRight, Zap } from 'lucide-react';

export default function RerouteNotificationBanner({ event, onDismiss }) {
  if (!event) return null;

  return (
    <div className="p-4 rounded-2xl bg-gradient-to-r from-rose-950/80 via-slate-900/90 to-amber-950/80 border border-rose-500/40 shadow-2xl shadow-rose-950/50 flex items-center justify-between gap-4 backdrop-blur-xl animate-in fade-in slide-in-from-top-3 duration-300">
      <div className="flex items-center space-x-3.5">
        <div className="p-2.5 rounded-xl bg-rose-500/20 text-rose-400 border border-rose-500/30 shrink-0 glow-rose">
          <Zap className="w-5 h-5 animate-pulse" />
        </div>
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-sm font-black text-white tracking-tight">Dynamic Reroute Triggered</span>
            <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 text-xs font-mono font-bold">
              Saved {event.predicted_time_saved_minutes || '2.0'} mins
            </span>
          </div>
          <p className="text-xs text-slate-300 font-mono">
            {event.reason || 'Dynamic arrival-time prediction bypassed a newly forming bottleneck.'}
          </p>
        </div>
      </div>

      <div className="flex items-center space-x-2">
        <button
          onClick={onDismiss}
          className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-white/[0.08] transition border border-transparent hover:border-white/[0.08]"
          title="Dismiss notification"
        >
          <X className="w-4 h-4" />
        </button>
      </div>
    </div>
  );
}

