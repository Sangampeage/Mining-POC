import React, { useMemo } from 'react';
import type { NodeScore } from '../types';
import {
  getHealthBand, healthBadgeClass, contaminationBadgeClass,
  healthBandColor, getDegradationBand
} from '../types';
import { Activity, AlertTriangle, TrendingDown, Zap } from 'lucide-react';

interface Props {
  nodes: NodeScore[];
  onNavigate: (page: any) => void;
}

function KpiCard({ label, value, sub, color, icon }: {
  label: string; value: string | number; sub?: string;
  color: string; icon: React.ReactNode;
}) {
  return (
    <div className="card flex items-start gap-4">
      <div className={`w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0`}
        style={{ background: `${color}22`, border: `1px solid ${color}44` }}>
        <span style={{ color }}>{icon}</span>
      </div>
      <div>
        <p className="stat-value" style={{ color }}>{value}</p>
        <p className="stat-label">{label}</p>
        {sub && <p className="text-xs text-gray-500 mt-1">{sub}</p>}
      </div>
    </div>
  );
}

export default function OverviewPage({ nodes, onNavigate }: Props) {
  const stats = useMemo(() => {
    const withScores = nodes.filter(n => n.mshi !== null);
    const avgMshi = withScores.length
      ? Math.round(withScores.reduce((s, n) => s + (n.mshi ?? 0), 0) / withScores.length)
      : null;
    const criticalCount = nodes.filter(n => n.mshi !== null && n.mshi < 21).length;
    const poorCount     = nodes.filter(n => n.mshi !== null && n.mshi >= 21 && n.mshi < 41).length;
    const alertCount    = nodes.filter(n =>
      (n.mshi !== null && n.mshi < 40) || (n.msdi !== null && n.msdi > 60)
    ).length;
    const degradingCount = nodes.filter(n => n.msdi !== null && n.msdi > 40).length;
    return { avgMshi, criticalCount, poorCount, alertCount, degradingCount, total: nodes.length };
  }, [nodes]);

  const sorted = useMemo(() =>
    [...nodes].sort((a, b) => (a.mshi ?? 999) - (b.mshi ?? 999)),
    [nodes]
  );

  return (
    <div className="p-6 space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white">Field Overview</h1>
        <p className="text-gray-500 text-sm mt-1">
          Real-time soil intelligence across {stats.total} monitoring nodes · Jharkhand Mining Zone
        </p>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard
          label="Avg Site Health (MSHI)"
          value={stats.avgMshi ?? '—'}
          sub="Higher is better (0–100)"
          color={stats.avgMshi
            ? healthBandColor(getHealthBand(stats.avgMshi))
            : '#6b7280'}
          icon={<Activity size={18} />}
        />
        <KpiCard
          label="Active Alerts"
          value={stats.alertCount}
          sub="MSHI < 40 or MSDI > 60"
          color={stats.alertCount > 0 ? '#ef4444' : '#22d3a5'}
          icon={<AlertTriangle size={18} />}
        />
        <KpiCard
          label="Degrading Zones"
          value={stats.degradingCount}
          sub="MSDI > 40 (active deterioration)"
          color={stats.degradingCount > 0 ? '#f97316' : '#22d3a5'}
          icon={<TrendingDown size={18} />}
        />
        <KpiCard
          label="Critical Nodes"
          value={stats.criticalCount}
          sub="MSHI 0–20 (immediate action)"
          color={stats.criticalCount > 0 ? '#ef4444' : '#22d3a5'}
          icon={<Zap size={18} />}
        />
      </div>

      {/* Node Table */}
      <div className="card p-0 overflow-hidden">
        <div className="px-5 py-4 border-b border-bg-border flex items-center justify-between">
          <h2 className="font-semibold text-white text-sm">Node Status Table</h2>
          <button onClick={() => onNavigate('alerts')} className="text-xs text-teal-400 hover:text-teal-300 transition-colors">
            View alerts →
          </button>
        </div>
        <div className="overflow-x-auto">
          <table className="data-table">
            <thead>
              <tr>
                <th>Node</th>
                <th>Location</th>
                <th>MSHI</th>
                <th>Health</th>
                <th>MSDI</th>
                <th>Degradation</th>
                <th>Contamination</th>
                <th>pH</th>
                <th>EC (mS/cm)</th>
                <th>Moisture %</th>
                <th>Last Update</th>
              </tr>
            </thead>
            <tbody>
              {sorted.map(node => {
                const band = getHealthBand(node.mshi);
                const isAlert = (node.mshi !== null && node.mshi < 40) ||
                                (node.msdi !== null && node.msdi > 60);
                return (
                  <tr key={node.node_id}
                    className={isAlert ? 'bg-red-500/5' : ''}>
                    <td>
                      <div className="flex items-center gap-2">
                        {isAlert && (
                          <span className="w-1.5 h-1.5 rounded-full bg-red-400 animate-pulse-slow" />
                        )}
                        <span className="font-mono text-xs text-gray-400">{node.node_id}</span>
                      </div>
                    </td>
                    <td className="text-gray-300 max-w-[160px] truncate">{node.label}</td>
                    <td>
                      <span className="font-bold tabular-nums"
                        style={{ color: healthBandColor(band) }}>
                        {node.mshi !== null ? node.mshi.toFixed(1) : '—'}
                      </span>
                    </td>
                    <td><span className={healthBadgeClass(band)}>{band}</span></td>
                    <td>
                      <span className={`font-bold tabular-nums ${
                        (node.msdi ?? 0) > 60 ? 'text-red-400' :
                        (node.msdi ?? 0) > 40 ? 'text-orange-400' : 'text-gray-400'
                      }`}>
                        {node.msdi !== null ? node.msdi.toFixed(1) : '—'}
                      </span>
                    </td>
                    <td>
                      <span className={`text-xs ${
                        (node.msdi ?? 0) > 60 ? 'text-red-400' :
                        (node.msdi ?? 0) > 40 ? 'text-orange-400' :
                        'text-teal-400'
                      }`}>
                        {getDegradationBand(node.msdi)}
                      </span>
                    </td>
                    <td>
                      <span className={contaminationBadgeClass(node.contamination_band)}>
                        {node.contamination_band ?? '—'}
                      </span>
                    </td>
                    <td className="font-mono text-xs text-gray-300">
                      {node.ph?.toFixed(1) ?? '—'}
                    </td>
                    <td className="font-mono text-xs text-gray-300">
                      {node.ec?.toFixed(2) ?? '—'}
                    </td>
                    <td className="font-mono text-xs text-gray-300">
                      {node.moisture?.toFixed(1) ?? '—'}
                    </td>
                    <td className="text-xs text-gray-500">
                      {node.last_reading_time
                        ? new Date(node.last_reading_time).toLocaleTimeString()
                        : '—'}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          {nodes.length === 0 && (
            <div className="py-16 text-center text-gray-600 text-sm">
              Waiting for first readings from MQTT broker…
            </div>
          )}
        </div>
      </div>

      {/* Quick legend */}
      <div className="card-sm flex flex-wrap gap-4">
        <p className="text-xs text-gray-500 w-full font-medium uppercase tracking-wider mb-1">
          MSHI Health Bands
        </p>
        {[
          { band: 'Excellent', range: '81–100', color: '#22d3a5' },
          { band: 'Good',      range: '61–80',  color: '#84cc16' },
          { band: 'Moderate',  range: '41–60',  color: '#f59e0b' },
          { band: 'Poor',      range: '21–40',  color: '#f97316' },
          { band: 'Critical',  range: '0–20',   color: '#ef4444' },
        ].map(({ band, range, color }) => (
          <div key={band} className="flex items-center gap-1.5 text-xs">
            <span className="w-2.5 h-2.5 rounded-sm" style={{ background: color }} />
            <span className="text-gray-400">{band}</span>
            <span className="text-gray-600">{range}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
