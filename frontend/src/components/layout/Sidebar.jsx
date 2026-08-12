import React from 'react';
import { 
  LayoutDashboard, 
  Navigation, 
  Activity, 
  GitCompare, 
  Cpu, 
  BarChart3,
  ShieldCheck
} from 'lucide-react';

export default function Sidebar({ activeTab, setActiveTab }) {
  const navItems = [
    { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard },
    { id: 'routing', label: 'Emergency Routing', icon: Navigation },
    { id: 'traffic', label: 'Live Traffic', icon: Activity },
    { id: 'comparison', label: 'Route Comparison', icon: GitCompare },
    { id: 'simulation', label: 'Simulation', icon: Cpu },
    { id: 'ml', label: 'ML Performance', icon: BarChart3 },
  ];

  return (
    <aside className="w-64 glass-panel min-h-screen border-r border-white/[0.08] p-5 flex flex-col justify-between shrink-0 select-none">
      <div className="space-y-6">
        {/* Brand Header */}
        <div className="flex items-center space-x-3 px-2 py-3 border-b border-white/[0.08]">
          <div className="relative">
            <img src="/logo.png" alt="ResQRoute AI Logo" className="w-9 h-9 object-contain" />
            <span className="absolute -top-0.5 -right-0.5 w-2.5 h-2.5 rounded-full bg-cyan-400 animate-ping" />
            <span className="absolute -top-0.5 -right-0.5 w-2.5 h-2.5 rounded-full bg-cyan-400" />
          </div>
          <div>
            <h1 className="text-base font-black bg-gradient-to-r from-white via-slate-100 to-cyan-300 bg-clip-text text-transparent tracking-tight">
              ResQRoute AI
            </h1>
            <p className="text-[10px] text-cyan-400/90 font-mono font-medium tracking-wide uppercase">Emergency Control</p>
          </div>
        </div>

        {/* Navigation Item List */}
        <nav className="space-y-1.5">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl text-xs font-semibold transition-all duration-200 ${
                  isActive
                    ? 'bg-gradient-to-r from-cyan-500/20 via-cyan-500/10 to-transparent text-cyan-300 border border-cyan-500/35 shadow-lg shadow-cyan-500/10'
                    : 'text-slate-400 hover:text-slate-100 hover:bg-white/[0.04] border border-transparent'
                }`}
              >
                <div className="flex items-center space-x-3">
                  <Icon className={`w-4 h-4 transition-colors ${isActive ? 'text-cyan-400' : 'text-slate-400'}`} />
                  <span>{item.label}</span>
                </div>
                {isActive && (
                  <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 shadow-sm shadow-cyan-400" />
                )}
              </button>
            );
          })}
        </nav>
      </div>

      {/* System Telemetry Footer */}
      <div className="p-3.5 rounded-xl bg-slate-900/60 border border-white/[0.06] text-[11px] space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-slate-400 font-medium">Data Pipeline:</span>
          <span className="px-2 py-0.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-400 text-[10px] font-mono font-bold">
            MOCK MODE
          </span>
        </div>
        <div className="text-[10px] font-mono text-slate-500 flex items-center justify-between">
          <span>Engine: SUMO + XGB</span>
          <ShieldCheck className="w-3 h-3 text-cyan-400" />
        </div>
      </div>
    </aside>
  );
}

