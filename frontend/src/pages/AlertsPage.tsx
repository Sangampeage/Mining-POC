import { useMemo } from 'react';
import type { NodeScore } from '../types';
import {
  getHealthBand, healthBandColor, healthBadgeClass,
  contaminationBadgeClass, getDegradationBand
} from '../types';
import {
  AlertTriangle, TrendingDown, ShieldAlert, ChevronRight,
  CheckCircle, FlaskConical
} from 'lucide-react';

interface Props {
  nodes: NodeScore[];
}

type AlertType = 'health' | 'degradation' | 'contamination';

interface AlertItem {
  node: NodeScore;
  types: AlertType[];
  severity: 'critical' | 'warning';
}

function parseActions(decisionText: string | null): string[] {
  if (!decisionText) return [];
  return decisionText.split(' · ').filter(Boolean);
}

function AlertCard({ item }: { item: AlertItem }) {
  const { node, types, severity } = item;
  const band = getHealthBand(node.mshi);
  const actions = parseActions(node.decision_text);
  const borderColor = severity === 'critical' ? '#ef4444' : '#f97316';

  return (
    <div
      className="card animate-slide-up"
      style={{ borderLeft: `3px solid ${borderColor}` }}
    >
      {/* Header */}
      <div className="flex items-start justify-between gap-4 mb-4">
        <div className="flex items-start gap-3">
          <div
            className="w-9 h-9 rounded-lg flex items-center justify-center flex-shrink-0 mt-0.5"
            style={{ background: `${borderColor}22`, border: `1px solid ${borderColor}44` }}
          >
            <AlertTriangle size={16} style={{ color: borderColor }} />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <span className="font-mono text-xs text-gray-500">{node.node_id}</span>
              <span className={healthBadgeClass(band)}>{band}</span>
              <span className={contaminationBadgeClass(node.contamination_band)}>
                {node.contamination_band ?? '—'}
              </span>
            </div>
            <h3 className="font-semibold text-white mt-1">{node.label}</h3>
            <div className="flex flex-wrap gap-2 mt-1.5">
              {types.includes('health') && (
                <span className="text-xs text-red-400 flex items-center gap-1">
                  <ShieldAlert size={11} /> MSHI {node.mshi?.toFixed(1)} &lt; 40
                </span>
              )}
              {types.includes('degradation') && (
                <span className="text-xs text-orange-400 flex items-center gap-1">
                  <TrendingDown size={11} /> MSDI {node.msdi?.toFixed(1)} &gt; 60
                </span>
              )}
              {types.includes('contamination') && (
                <span className="text-xs text-amber-400 flex items-center gap-1">
                  <FlaskConical size={11} /> Contamination {node.contamination_band}
                </span>
              )}
            </div>
          </div>
        </div>

        <div className="text-right flex-shrink-0">
          <p className="text-3xl font-bold tabular-nums" style={{ color: healthBandColor(band) }}>
            {node.mshi?.toFixed(1) ?? '—'}
          </p>
          <p className="text-xs text-gray-500">MSHI</p>
          <p className="text-sm font-medium tabular-nums mt-1"
            style={{ color: (node.msdi ?? 0) > 60 ? '#ef4444' : '#f97316' }}>
            MSDI {node.msdi?.toFixed(1) ?? '—'}
          </p>
          <p className="text-xs text-gray-600">{getDegradationBand(node.msdi)}</p>
        </div>
      </div>

      {/* Soil parameters snapshot */}
      <div className="grid grid-cols-3 sm:grid-cols-6 gap-2 mb-4">
        {[
          { label: 'pH',       value: node.ph?.toFixed(1) },
          { label: 'N',        value: node.nitrogen?.toFixed(0) },
          { label: 'P',        value: node.phosphorus?.toFixed(0) },
          { label: 'K',        value: node.potassium?.toFixed(0) },
          { label: 'Moisture', value: node.moisture?.toFixed(1) + '%' },
          { label: 'EC',       value: node.ec?.toFixed(2) },
        ].map(({ label, value }) => (
          <div key={label} className="bg-bg-panel rounded-lg px-2 py-1.5 text-center">
            <p className="text-[10px] text-gray-600 uppercase">{label}</p>
            <p className="text-xs font-mono text-gray-300">{value ?? '—'}</p>
          </div>
        ))}
      </div>

      {/* Recommended actions */}
      {actions.length > 0 && (
        <div className="space-y-2">
          <p className="text-xs font-medium text-gray-500 uppercase tracking-wider flex items-center gap-1.5">
            <ChevronRight size={12} className="text-teal-400" />
            Recommended Actions
          </p>
          {actions.map((action, i) => (
            <div key={i} className="flex items-start gap-2.5 bg-bg-panel rounded-lg px-3 py-2.5">
              <span className="w-5 h-5 rounded-full bg-teal-600/20 text-teal-400 text-[10px] font-bold flex items-center justify-center flex-shrink-0 mt-0.5">
                {i + 1}
              </span>
              <p className="text-sm text-gray-300 leading-relaxed">{action}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function AlertsPage({ nodes }: Props) {
  const alerts = useMemo((): AlertItem[] => {
    return nodes
      .map(node => {
        const types: AlertType[] = [];
        const healthAlert = node.mshi !== null && node.mshi < 40;
        const degradationAlert = node.msdi !== null && node.msdi > 60;
        const contaminationAlert = node.contamination_band === 'High' ||
                                   node.contamination_band === 'Critical';

        if (healthAlert) types.push('health');
        if (degradationAlert) types.push('degradation');
        if (contaminationAlert) types.push('contamination');

        if (types.length === 0) return null;

        const severity: 'critical' | 'warning' =
          (node.mshi !== null && node.mshi < 21) ||
          node.contamination_band === 'Critical' ||
          (node.msdi !== null && node.msdi > 80)
            ? 'critical'
            : 'warning';

        return { node, types, severity };
      })
      .filter((a): a is AlertItem => a !== null)
      .sort((a, b) => {
        if (a.severity !== b.severity) return a.severity === 'critical' ? -1 : 1;
        return (a.node.mshi ?? 999) - (b.node.mshi ?? 999);
      });
  }, [nodes]);

  const healthyCount = nodes.length - alerts.length;

  return (
    <div className="p-6 space-y-6 animate-fade-in">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Active Alerts</h1>
          <p className="text-gray-500 text-sm mt-1">
            Nodes breaching MSHI &lt; 40, MSDI &gt; 60, or elevated contamination
          </p>
        </div>
        <div className="flex gap-3">
          <div className="card-sm text-center px-4 py-2">
            <p className="text-2xl font-bold text-red-400">{alerts.length}</p>
            <p className="text-xs text-gray-500">Alerts</p>
          </div>
          <div className="card-sm text-center px-4 py-2">
            <p className="text-2xl font-bold text-teal-400">{healthyCount}</p>
            <p className="text-xs text-gray-500">Healthy</p>
          </div>
        </div>
      </div>

      {alerts.length === 0 ? (
        <div className="card flex flex-col items-center justify-center py-20 text-center">
          <CheckCircle size={40} className="text-teal-400 mb-4 opacity-80" />
          <h2 className="text-lg font-semibold text-white">All nodes within thresholds</h2>
          <p className="text-gray-500 text-sm mt-2 max-w-sm">
            No nodes currently exceed MSHI &lt; 40 or MSDI &gt; 60 alert thresholds.
            Live updates will appear here automatically.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {alerts.map(item => (
            <AlertCard key={item.node.node_id} item={item} />
          ))}
        </div>
      )}
    </div>
  );
}
