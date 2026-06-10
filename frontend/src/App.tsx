import React, { useState, useEffect, useCallback, useRef } from 'react';
import './index.css';
import type { NodeScore } from './types';
import { API_BASE, WS_URL } from './types';
import OverviewPage from './pages/OverviewPage';
import MapPage from './pages/MapPage';
import TrendsPage from './pages/TrendsPage';
import AlertsPage from './pages/AlertsPage';
import {
  LayoutDashboard, Map, TrendingUp, Bell,
  Activity, Wifi, WifiOff, RefreshCw
} from 'lucide-react';

type Page = 'overview' | 'map' | 'trends' | 'alerts';

const NAV_ITEMS: { id: Page; label: string; icon: React.ReactNode }[] = [
  { id: 'overview', label: 'Overview',  icon: <LayoutDashboard size={18} /> },
  { id: 'map',      label: 'Field Map', icon: <Map size={18} /> },
  { id: 'trends',   label: 'Trends',    icon: <TrendingUp size={18} /> },
  { id: 'alerts',   label: 'Alerts',    icon: <Bell size={18} /> },
];

export default function App() {
  const [page, setPage] = useState<Page>('overview');
  const [nodes, setNodes] = useState<NodeScore[]>([]);
  const [wsConnected, setWsConnected] = useState(false);
  const [lastUpdate, setLastUpdate] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const wsRef = useRef<WebSocket | null>(null);

  // Fetch all nodes (REST)
  const fetchNodes = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/nodes`);
      if (res.ok) {
        const data: NodeScore[] = await res.json();
        setNodes(data);
      }
    } catch (e) {
      console.error('Failed to fetch nodes:', e);
    } finally {
      setLoading(false);
    }
  }, []);

  // Live updates via WebSocket
  const connectWS = useCallback(() => {
    if (wsRef.current) wsRef.current.close();
    const ws = new WebSocket(WS_URL);
    wsRef.current = ws;

    ws.onopen = () => {
      setWsConnected(true);
      console.log('WebSocket connected');
    };

    ws.onmessage = (evt) => {
      try {
        const record = JSON.parse(evt.data);
        setLastUpdate(new Date().toLocaleTimeString());
        setNodes(prev => {
          const idx = prev.findIndex(n => n.node_id === record.node_id);
          const updated: NodeScore = {
            ...prev[idx],
            node_id: record.node_id,
            label: prev[idx]?.label ?? `Node ${record.node_id}`,
            lat: record.lat,
            lon: record.lon,
            data_source: record.data_source,
            created_at: prev[idx]?.created_at ?? record.timestamp,
            mshi: record.mshi,
            msdi: record.msdi,
            contamination_band: record.contamination_band,
            decision_text: record.decision_text,
            last_reading_time: record.timestamp,
            ph: record.ph, nitrogen: record.nitrogen,
            phosphorus: record.phosphorus, potassium: record.potassium,
            moisture: record.moisture, temperature: record.temperature,
            ec: record.ec, weather_temp: record.weather_temp,
            weather_rain: record.weather_rain,
          };
          if (idx === -1) return [...prev, updated];
          const next = [...prev];
          next[idx] = updated;
          return next;
        });
      } catch (e) {
        console.error('WS parse error:', e);
      }
    };

    ws.onclose = () => {
      setWsConnected(false);
      // Reconnect after 3 seconds
      setTimeout(connectWS, 3000);
    };

    ws.onerror = () => ws.close();
  }, []);

  useEffect(() => {
    fetchNodes();
    connectWS();
    return () => wsRef.current?.close();
  }, [fetchNodes, connectWS]);

  const alertCount = nodes.filter(
    n => (n.mshi !== null && n.mshi < 40) || (n.msdi !== null && n.msdi > 60)
  ).length;

  return (
    <div className="flex h-screen overflow-hidden bg-bg-base">
      {/* ── SIDEBAR ── */}
      <aside className="w-60 flex-shrink-0 flex flex-col bg-bg-surface border-r border-bg-border">
        {/* Logo */}
        <div className="px-5 py-5 border-b border-bg-border">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-teal-600 flex items-center justify-center shadow-glow-teal">
              <Activity size={16} className="text-white" />
            </div>
            <div>
              <p className="text-sm font-bold text-white leading-none">MineSoilIQ</p>
              <p className="text-[10px] text-gray-500 mt-0.5 uppercase tracking-widest">POC v1.0</p>
            </div>
          </div>
        </div>

        {/* Nav */}
        <nav className="flex-1 px-3 py-4 space-y-1">
          {NAV_ITEMS.map(item => (
            <button
              key={item.id}
              onClick={() => setPage(item.id)}
              className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-150 ${
                page === item.id
                  ? 'bg-teal-600/20 text-teal-400 border border-teal-500/30'
                  : 'text-gray-400 hover:text-gray-200 hover:bg-bg-card'
              }`}
            >
              {item.icon}
              {item.label}
              {item.id === 'alerts' && alertCount > 0 && (
                <span className="ml-auto bg-red-500 text-white text-[10px] font-bold rounded-full w-5 h-5 flex items-center justify-center animate-pulse-slow">
                  {alertCount}
                </span>
              )}
            </button>
          ))}
        </nav>

        {/* Status footer */}
        <div className="px-4 py-4 border-t border-bg-border space-y-2">
          <div className="flex items-center gap-2 text-xs">
            {wsConnected
              ? <Wifi size={12} className="text-teal-400" />
              : <WifiOff size={12} className="text-red-400" />}
            <span className={wsConnected ? 'text-teal-400' : 'text-red-400'}>
              {wsConnected ? 'Live connected' : 'Reconnecting…'}
            </span>
          </div>
          {lastUpdate && (
            <div className="flex items-center gap-2 text-xs text-gray-600">
              <RefreshCw size={10} />
              <span>Updated {lastUpdate}</span>
            </div>
          )}
          <div className="text-xs text-gray-600">
            {nodes.length} nodes active
          </div>
        </div>
      </aside>

      {/* ── MAIN CONTENT ── */}
      <main className="flex-1 overflow-auto">
        {loading ? (
          <div className="flex items-center justify-center h-full">
            <div className="text-center">
              <div className="w-10 h-10 border-2 border-teal-500 border-t-transparent rounded-full animate-spin mx-auto mb-3" />
              <p className="text-gray-400 text-sm">Connecting to MineSoilIQ backend…</p>
            </div>
          </div>
        ) : (
          <>
            {page === 'overview' && <OverviewPage nodes={nodes} onNavigate={setPage} />}
            {page === 'map'      && <MapPage nodes={nodes} />}
            {page === 'trends'   && <TrendsPage nodes={nodes} />}
            {page === 'alerts'   && <AlertsPage nodes={nodes} />}
          </>
        )}
      </main>
    </div>
  );
}
