import React, { useState, useEffect } from 'react';
import { Clock, Radio, Activity, CheckCircle2, Server, ToggleLeft, ToggleRight, ShieldAlert } from 'lucide-react';
import { getMockMode, setMockMode } from '../../services/api';

export default function Header({ activeTabLabel }) {
  const [time, setTime] = useState(new Date().toLocaleTimeString());
  const [isMock, setIsMock] = useState(getMockMode());

  useEffect(() => {
    const timer = setInterval(() => {
      setTime(new Date().toLocaleTimeString());
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  const handleToggleMode = () => {
    const newMode = !isMock;
    setMockMode(newMode);
    setIsMock(newMode);
  };

  return (
    <header className="glass-panel sticky top-0 z-40 px-8 py-4 border-b border-white/[0.08] flex flex-wrap items-center justify-between gap-4 backdrop-blur-xl">
      <div className="flex items-center space-x-3">
        <div className="flex items-center space-x-2.5">
          <h2 className="text-xl font-black text-white tracking-tight">{activeTabLabel}</h2>
          <span className="text-xs text-slate-500 font-mono font-medium">/ Operations Room</span>
        </div>
      </div>

      <div className="flex items-center space-x-3.5">
        {/* Active Dispatch Status Badge */}
        <div className="hidden sm:flex items-center space-x-2 px-3 py-1.5 rounded-full bg-rose-500/10 border border-rose-500/25 text-rose-400 text-xs font-mono font-semibold">
          <span className="w-2 h-2 rounded-full bg-rose-500 animate-ping" />
          <span>EMERGENCY DISPATCH ACTIVE</span>
        </div>

        {/* Mode Toggle Switch */}
        <button
          onClick={handleToggleMode}
          className={`px-3.5 py-1.5 rounded-full text-xs font-mono font-semibold flex items-center space-x-2 border transition-all duration-200 ${
            isMock
              ? 'bg-amber-950/60 border-amber-500/40 text-amber-300 hover:bg-amber-950/80 shadow-sm shadow-amber-500/10'
              : 'bg-emerald-950/60 border-emerald-500/40 text-emerald-300 hover:bg-emerald-950/80 shadow-sm shadow-emerald-500/10'
          }`}
          title="Click to toggle between Live FastAPI API and Mock Data Mode"
        >
          {isMock ? (
            <>
              <ToggleLeft className="w-4 h-4 text-amber-400" />
              <span>Mock Data</span>
            </>
          ) : (
            <>
              <ToggleRight className="w-4 h-4 text-emerald-400" />
              <span>FastAPI Live</span>
            </>
          )}
        </button>

        {/* Live System Clock */}
        <div className="flex items-center space-x-2 text-xs font-mono text-slate-200 bg-slate-900/80 px-3.5 py-1.5 rounded-full border border-white/[0.08] shadow-inner">
          <Clock className="w-3.5 h-3.5 text-cyan-400" />
          <span>{time}</span>
        </div>
      </div>
    </header>
  );
}

