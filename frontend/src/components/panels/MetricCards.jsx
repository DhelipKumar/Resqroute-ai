import React from 'react';
import { ShieldAlert, Clock, Route, Activity, RefreshCw } from 'lucide-react';

export default function MetricCards({ emergencyData }) {
  const cards = [
    {
      title: 'Active Emergency',
      value: emergencyData?.vehicleId || 'AMB-104',
      subtext: emergencyData?.urgencyLevel || 'CRITICAL (Level 1)',
      icon: ShieldAlert,
      color: 'text-rose-400',
      bgColor: 'bg-rose-500/10 border-rose-500/30 glow-rose',
    },
    {
      title: 'Predicted ETA',
      value: emergencyData?.predictedEta || '14 min',
      subtext: 'Optimal Flow (08:14 AM)',
      icon: Clock,
      color: 'text-emerald-400',
      bgColor: 'bg-emerald-500/10 border-emerald-500/30 glow-emerald',
    },
    {
      title: 'Route Distance',
      value: emergencyData ? `${emergencyData.distanceKm} km` : '8.4 km',
      subtext: 'Via Poonamallee Bypass',
      icon: Route,
      color: 'text-cyan-400',
      bgColor: 'bg-cyan-500/10 border-cyan-500/30 glow-cyan',
    },
    {
      title: 'Traffic Status',
      value: emergencyData?.trafficStatus || 'Surge Avoided',
      subtext: 'Predictive Clear Corridor',
      icon: Activity,
      color: 'text-amber-400',
      bgColor: 'bg-amber-500/10 border-amber-500/30',
    },
    {
      title: 'Number of Reroutes',
      value: emergencyData ? `${emergencyData.reroutesCount} Adjustments` : '2 Adjustments',
      subtext: 'Dynamic TraCI Feedback',
      icon: RefreshCw,
      color: 'text-indigo-400',
      bgColor: 'bg-indigo-500/10 border-indigo-500/30',
    },
  ];

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
      {cards.map((card, idx) => {
        const IconComponent = card.icon;
        return (
          <div
            key={idx}
            className={`glass-card p-4 rounded-2xl space-y-2.5 border ${card.bgColor} relative overflow-hidden group`}
          >
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-mono font-bold uppercase tracking-wider text-slate-400">
                {card.title}
              </span>
              <div className="p-2 rounded-xl bg-slate-900/80 border border-white/[0.08] transition-transform group-hover:scale-110">
                <IconComponent className={`w-4 h-4 ${card.color}`} />
              </div>
            </div>
            <div className="text-2xl font-black text-white tracking-tight truncate font-mono">
              {card.value}
            </div>
            <p className="text-[11px] text-slate-400 truncate font-mono">{card.subtext}</p>
          </div>
        );
      })}
    </div>
  );
}

