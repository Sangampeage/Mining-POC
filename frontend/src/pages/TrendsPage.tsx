import { useState, useEffect, useMemo } from 'react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  Legend, ResponsiveContainer, ReferenceLine
} from 'recharts';
import type { NodeScore, ScoreHistory } from '../types';
import { API_BASE, healthBandColor, getHealthBand } from '../types';
import { TrendingUp, Calendar, Activity } from 'lucide-react';

interface Props {
  nodes: NodeScore[];
}

type MetricKey = 'ph' | 'nitrogen' | 'phosphorus' | 'potassium' | 'moisture' | 'mshi' | 'msdi';

const METRICS: { key: MetricKey; label: string; color: string; unit: string }[] = [
  { key: 'mshi',       label: 'MSHI',     color: '#22d3a5', unit: '' },
  { key: 'msdi',       label: 'MSDI',     color: '#f97316', unit: '' },
  { key: 'ph',         label: 'pH',       color: '#60a5fa', unit: '' },
  { key: 'nitrogen',   label: 'N',        color: '#a78bfa', unit: 'mg/kg' },
  { key: 'phosphorus', label: 'P',        color: '#f472b6', unit: 'mg/kg' },
  { key: 'potassium',  label: 'K',        color: '#fb923c', unit: 'mg/kg' },
  { key: 'moisture',   label: 'Moisture', color: '#38bdf8', unit: '%' },
];

function formatDate(ts: string) {
  const d = new Date(ts);
  return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
}

export default function TrendsPage({ nodes }: Props) {
  const [selectedNode, setSelectedNode] = useState<string>(nodes[0]?.node_id ?? '');
  const [days, setDays] = useState<30 | 90>(30);
  const [activeMetrics, setActiveMetrics] = useState<Set<MetricKey>>(
    new Set(['mshi', 'msdi', 'ph', 'moisture'])
  );
  const [history, setHistory] = useState<ScoreHistory[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (nodes.length > 0 && !selectedNode) {
      setSelectedNode(nodes[0].node_id);
    }
  }, [nodes, selectedNode]);

  useEffect(() => {
    if (!selectedNode) return;
    setLoading(true);
    fetch(`${API_BASE}/nodes/${selectedNode}/trend?days=${days}`)
      .then(res => res.ok ? res.json() : [])
      .then((data: ScoreHistory[]) => setHistory(data))
      .catch(() => setHistory([]))
      .finally(() => setLoading(false));
  }, [selectedNode, days]);

  const chartData = useMemo(() =>
    history.map(row => ({
      ...row,
      date: formatDate(row.timestamp),
      ts: new Date(row.timestamp).getTime(),
    })),
    [history]
  );

  const selectedNodeInfo = nodes.find(n => n.node_id === selectedNode);

  const toggleMetric = (key: MetricKey) => {
    setActiveMetrics(prev => {
      const next = new Set(prev);
      if (next.has(key)) {
        if (next.size > 1) next.delete(key);
      } else {
        next.add(key);
      }
      return next;
    });
  };

  const showAlertBands = activeMetrics.has('mshi') || activeMetrics.has('msdi');

  return (
    <div className="p-6 space-y-6 animate-fade-in">
      <div>
        <h1 className="text-2xl font-bold text-white">Trend Analysis</h1>
        <p className="text-gray-500 text-sm mt-1">
          Historical parameter trends · select node and time window
        </p>
      </div>

      {/* Controls */}
      <div className="card flex flex-wrap gap-4 items-end">
        <div className="flex-1 min-w-[180px]">
          <label className="text-xs text-gray-500 uppercase tracking-wider block mb-1.5">Node</label>
          <select
            value={selectedNode}
            onChange={e => setSelectedNode(e.target.value)}
            className="w-full bg-bg-panel border border-bg-border rounded-lg px-3 py-2 text-sm text-gray-200 focus:outline-none focus:border-teal-500/50"
          >
            {nodes.map(n => (
              <option key={n.node_id} value={n.node_id}>
                {n.node_id} — {n.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="text-xs text-gray-500 uppercase tracking-wider block mb-1.5">Time Window</label>
          <div className="flex gap-1">
            {([30, 90] as const).map(d => (
              <button
                key={d}
                onClick={() => setDays(d)}
                className={`px-4 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-1.5 ${
                  days === d
                    ? 'bg-teal-600/20 text-teal-400 border border-teal-500/30'
                    : 'bg-bg-panel text-gray-400 border border-bg-border hover:text-gray-200'
                }`}
              >
                <Calendar size={13} />
                {d} days
              </button>
            ))}
          </div>
        </div>

        {selectedNodeInfo && (
          <div className="ml-auto text-right">
            <p className="text-xs text-gray-500">Current MSHI</p>
            <p className="text-2xl font-bold tabular-nums"
              style={{ color: healthBandColor(getHealthBand(selectedNodeInfo.mshi)) }}>
              {selectedNodeInfo.mshi?.toFixed(1) ?? '—'}
            </p>
          </div>
        )}
      </div>

      {/* Metric toggles */}
      <div className="flex flex-wrap gap-2">
        {METRICS.map(m => (
          <button
            key={m.key}
            onClick={() => toggleMetric(m.key)}
            className={`px-3 py-1.5 rounded-full text-xs font-medium border transition-all ${
              activeMetrics.has(m.key)
                ? 'border-transparent text-white'
                : 'border-bg-border text-gray-500 hover:text-gray-300'
            }`}
            style={activeMetrics.has(m.key) ? { background: `${m.color}22`, color: m.color, borderColor: `${m.color}44` } : {}}
          >
            {m.label}{m.unit ? ` (${m.unit})` : ''}
          </button>
        ))}
      </div>

      {/* Chart */}
      <div className="card p-4">
        {loading ? (
          <div className="flex items-center justify-center h-72 text-gray-500 text-sm">
            <div className="w-6 h-6 border-2 border-teal-500 border-t-transparent rounded-full animate-spin mr-3" />
            Loading trend data…
          </div>
        ) : chartData.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-72 text-gray-600">
            <TrendingUp size={32} className="mb-3 opacity-40" />
            <p className="text-sm">No historical data yet for this node.</p>
            <p className="text-xs mt-1">Readings will appear as the synthetic generator runs.</p>
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={360}>
            <LineChart data={chartData} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#252e42" />
              <XAxis
                dataKey="date"
                tick={{ fill: '#6b7280', fontSize: 11 }}
                axisLine={{ stroke: '#252e42' }}
                tickLine={false}
              />
              <YAxis
                tick={{ fill: '#6b7280', fontSize: 11 }}
                axisLine={{ stroke: '#252e42' }}
                tickLine={false}
                width={48}
              />
              <Tooltip
                contentStyle={{
                  background: '#1c2333',
                  border: '1px solid #252e42',
                  borderRadius: 8,
                  fontSize: 12,
                }}
                labelStyle={{ color: '#9ca3af' }}
              />
              <Legend wrapperStyle={{ fontSize: 12, color: '#9ca3af' }} />

              {showAlertBands && activeMetrics.has('mshi') && (
                <ReferenceLine y={40} stroke="#ef4444" strokeDasharray="4 4"
                  label={{ value: 'MSHI alert (40)', fill: '#ef4444', fontSize: 10, position: 'insideTopRight' }} />
              )}
              {showAlertBands && activeMetrics.has('msdi') && (
                <ReferenceLine y={60} stroke="#f97316" strokeDasharray="4 4"
                  label={{ value: 'MSDI alert (60)', fill: '#f97316', fontSize: 10, position: 'insideBottomRight' }} />
              )}

              {METRICS.filter(m => activeMetrics.has(m.key)).map(m => (
                <Line
                  key={m.key}
                  type="monotone"
                  dataKey={m.key}
                  name={m.label}
                  stroke={m.color}
                  strokeWidth={2}
                  dot={false}
                  activeDot={{ r: 4 }}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        )}

        {chartData.length > 0 && (
          <div className="flex items-center gap-4 mt-3 pt-3 border-t border-bg-border text-xs text-gray-500">
            <Activity size={12} />
            <span>{chartData.length} data points over last {days} days</span>
            {showAlertBands && (
              <>
                <span className="text-red-400">— — MSHI alert threshold (40)</span>
                <span className="text-orange-400">— — MSDI alert threshold (60)</span>
              </>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
