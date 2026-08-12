import React, { useState, useEffect } from 'react';
import { Activity, AlertTriangle, CheckCircle2, RefreshCw } from 'lucide-react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceLine } from 'recharts';
import { getLiveTrafficCorridors } from '../../services/api';

export default function LiveTrafficView() {
  const [corridors, setCorridors] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadData() {
      const data = await getLiveTrafficCorridors();
      setCorridors(data);
      setLoading(false);
    }
    loadData();
  }, []);

  if (loading) return <div className="p-12 text-center text-cyan-400 font-mono">Loading Corridor Telemetry...</div>;

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="glass-panel p-6 rounded-2xl border border-white/[0.08] flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <div className="p-2.5 rounded-xl bg-amber-500/10 text-amber-400 border border-amber-500/30">
            <Activity className="w-5 h-5 animate-pulse" />
          </div>
          <div>
            <h3 className="text-base font-black text-white tracking-tight">Live Traffic Corridor Telemetry</h3>
            <p className="text-xs text-slate-400 font-mono">Real-time segment speeds vs historical baseline and bottleneck threshold (30 km/h)</p>
          </div>
        </div>
        <span className="px-3.5 py-1 rounded-full text-xs font-mono font-bold bg-amber-950/80 border border-amber-500/40 text-amber-300">
          Live Monitoring
        </span>
      </div>

      {/* Recharts Speed Distribution Chart */}
      <div className="glass-panel p-6 rounded-2xl border border-white/[0.08] space-y-4">
        <h4 className="text-xs font-mono font-bold uppercase text-slate-300 tracking-wider">
          Current Speed (km/h) across Key Emergency Corridors
        </h4>
        <div className="h-[340px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={corridors} margin={{ top: 20, right: 30, left: 0, bottom: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="corridor" stroke="#64748b" tick={{ fontSize: 11, fontFamily: 'monospace' }} />
              <YAxis stroke="#64748b" unit=" km/h" tick={{ fontSize: 11, fontFamily: 'monospace' }} />
              <Tooltip
                contentStyle={{ backgroundColor: '#090d16', borderColor: 'rgba(255,255,255,0.1)', borderRadius: '12px', fontSize: '12px', fontFamily: 'monospace' }}
                itemStyle={{ color: '#06b6d4' }}
              />
              <ReferenceLine y={30} label={{ value: 'Critical Threshold (30 km/h)', fill: '#ff2a5f', fontSize: 11, fontFamily: 'monospace' }} stroke="#ff2a5f" strokeDasharray="4 4" />
              <Bar dataKey="speed" fill="#06b6d4" radius={[6, 6, 0, 0]} name="Current Speed" />
              <Bar dataKey="historicalAvg" fill="#334155" radius={[6, 6, 0, 0]} name="Historical Avg" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Corridor Table List */}
      <div className="glass-panel p-6 rounded-2xl border border-white/[0.08] space-y-4">
        <h4 className="text-xs font-mono font-bold uppercase text-slate-300 tracking-wider">
          Segment Health & Speed Diagnostics
        </h4>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-slate-950/80 text-slate-400 font-mono uppercase text-[10px] border-b border-white/[0.08]">
              <tr>
                <th className="p-3.5">Corridor Segment</th>
                <th className="p-3.5">Live Speed</th>
                <th className="p-3.5">Historical Avg</th>
                <th className="p-3.5">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/[0.06] font-mono">
              {corridors.map((c, idx) => (
                <tr key={idx} className="hover:bg-white/[0.03] transition">
                  <td className="p-3.5 font-bold text-white">{c.corridor}</td>
                  <td className="p-3.5 text-cyan-400 font-black text-sm">{c.speed} km/h</td>
                  <td className="p-3.5 text-slate-500">{c.historicalAvg} km/h</td>
                  <td className="p-3.5">
                    {c.speed < 20 ? (
                      <span className="px-2.5 py-0.5 rounded-full bg-rose-950/80 text-rose-400 border border-rose-500/40 flex items-center w-max space-x-1.5 font-bold">
                        <AlertTriangle className="w-3 h-3" />
                        <span>Congestion Bottleneck</span>
                      </span>
                    ) : c.speed < 35 ? (
                      <span className="px-2.5 py-0.5 rounded-full bg-amber-950/80 text-amber-300 border border-amber-500/40 w-max inline-block font-bold">
                        Moderate Flow
                      </span>
                    ) : (
                      <span className="px-2.5 py-0.5 rounded-full bg-emerald-950/80 text-emerald-300 border border-emerald-500/40 flex items-center w-max space-x-1.5 font-bold">
                        <CheckCircle2 className="w-3 h-3" />
                        <span>Clear Optimal</span>
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

