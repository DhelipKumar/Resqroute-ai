import React, { useState, useEffect } from 'react';
import { Play, Pause, RotateCcw, Cpu, Activity, Radio, CheckCircle2, ShieldAlert } from 'lucide-react';
import SimulationLogsPanel from '../panels/SimulationLogsPanel';
import {
  startSimulationApi,
  pauseSimulationApi,
  resetSimulationApi,
  getSimulationStatusApi,
} from '../../services/api';

export default function SimulationView() {
  const [scenario, setScenario] = useState('congestion_after_departure');
  const [isRunning, setIsRunning] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [step, setStep] = useState(0);
  const [logs, setLogs] = useState([]);

  useEffect(() => {
    async function checkStatus() {
      const st = await getSimulationStatusApi();
      setIsRunning(st.is_running || false);
      setIsPaused(st.is_paused || false);
      setStep(st.current_step || 0);
    }
    checkStatus();
  }, []);

  const addLog = (tag, message, type = 'info') => {
    const timeStr = new Date().toLocaleTimeString();
    setLogs((prev) => [{ timestamp: timeStr, tag, message, type }, ...prev]);
  };

  const handleStart = async () => {
    addLog('SUMO_START', `Initializing TraCI simulation for scenario '${scenario}'...`, 'info');
    const res = await startSimulationApi(scenario);
    if (res.success) {
      setIsRunning(true);
      setIsPaused(false);
      addLog('SUMO_RUNNING', `Simulation active on corridor network. Step: 10s`, 'info');
    }
  };

  const handlePause = async () => {
    addLog('SUMO_PAUSE', `Pausing TraCI timesteps at step ${step}s`, 'warning');
    const res = await pauseSimulationApi();
    setIsPaused(true);
  };

  const handleReset = async () => {
    addLog('SUMO_RESET', `Resetting SUMO vehicle positions, clock, and metrics to step 0`, 'info');
    const res = await resetSimulationApi();
    setIsRunning(false);
    setIsPaused(false);
    setStep(0);
  };

  return (
    <div className="space-y-6">
      {/* Simulation Controls Panel */}
      <div className="glass-panel p-6 rounded-2xl border border-white/[0.08] space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-white/[0.08] pb-4">
          <div className="flex items-center space-x-3">
            <div className="p-2.5 rounded-xl bg-cyan-500/10 text-cyan-400 border border-cyan-500/30 glow-cyan">
              <Cpu className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-black text-white tracking-tight">SUMO Micro-Simulation Manager</h3>
              <p className="text-xs text-slate-400 font-mono">Controlled vehicle flow experiment environment via TraCI protocol</p>
            </div>
          </div>

          <div className="flex items-center space-x-2.5 bg-slate-950/80 px-3.5 py-1.5 rounded-full border border-white/[0.08]">
            <span className={`w-2.5 h-2.5 rounded-full ${isRunning ? 'bg-emerald-400 animate-ping' : 'bg-slate-600'}`} />
            <span className="text-xs font-mono text-slate-300">
              Status: <span className="font-bold text-white">{isRunning ? (isPaused ? 'Paused' : 'Active Run') : 'Idle'}</span>
            </span>
          </div>
        </div>

        {/* Controls Grid */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 items-end">
          <div className="space-y-1.5 md:col-span-2">
            <label className="text-[11px] font-mono font-bold uppercase text-slate-400">Simulation Scenario</label>
            <select
              value={scenario}
              onChange={(e) => setScenario(e.target.value)}
              className="w-full bg-slate-950/90 border border-white/[0.08] rounded-xl px-3.5 py-2.5 text-xs font-mono text-white focus:outline-none focus:border-cyan-500 transition"
            >
              <option value="normal_traffic">🟢 Normal Traffic (Uniform low flow)</option>
              <option value="peak_traffic">🟡 Peak Traffic (High arterial density)</option>
              <option value="increasing_congestion">🟠 Increasing Congestion (Escalating insertion)</option>
              <option value="congestion_after_departure">🔴 Congestion Forming After Departure (Surge @ T+3m)</option>
              <option value="dynamic_congestion">🟣 Dynamic Congestion (Stochastic incidents)</option>
            </select>
          </div>

          {/* Action Buttons */}
          <div className="flex items-center space-x-2 md:col-span-2">
            <button
              onClick={handleStart}
              className="flex-1 py-2.5 px-4 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-white font-mono font-bold text-xs flex items-center justify-center space-x-2 transition shadow-lg shadow-emerald-600/20 glow-emerald"
            >
              <Play className="w-4 h-4 fill-current" />
              <span>Start</span>
            </button>

            <button
              onClick={handlePause}
              disabled={!isRunning}
              className="flex-1 py-2.5 px-4 rounded-xl bg-amber-600 hover:bg-amber-500 text-white font-mono font-bold text-xs flex items-center justify-center space-x-2 transition shadow-lg shadow-amber-600/20 disabled:opacity-40"
            >
              <Pause className="w-4 h-4 fill-current" />
              <span>Pause</span>
            </button>

            <button
              onClick={handleReset}
              className="flex-1 py-2.5 px-4 rounded-xl bg-slate-900 hover:bg-slate-800 text-slate-200 font-mono font-bold text-xs flex items-center justify-center space-x-2 transition border border-white/[0.08]"
            >
              <RotateCcw className="w-4 h-4" />
              <span>Reset</span>
            </button>
          </div>
        </div>
      </div>

      {/* Simulation Event Logs Stream */}
      <SimulationLogsPanel logs={logs} />
    </div>
  );
}

