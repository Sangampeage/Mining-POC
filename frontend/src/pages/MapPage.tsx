import React, { useMemo } from 'react';
import { MapContainer, TileLayer, Marker, Popup, useMap } from 'react-leaflet';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import type { NodeScore } from '../types';
import {
  getHealthBand, healthBandColor, healthBadgeClass,
  contaminationBadgeClass, getDegradationBand
} from '../types';
import { MapPin, Droplets, Thermometer, Zap } from 'lucide-react';

interface Props {
  nodes: NodeScore[];
}

const CENTER: [number, number] = [23.834, 86.412];

function makeMarkerIcon(color: string, isAlert: boolean): L.DivIcon {
  const pulse = isAlert
    ? `<span style="position:absolute;inset:-4px;border-radius:50%;background:${color}33;animation:pulse 2s infinite"></span>`
    : '';
  return L.divIcon({
    className: '',
    html: `<div style="position:relative;width:28px;height:28px;display:flex;align-items:center;justify-content:center">
      ${pulse}
      <div style="width:18px;height:18px;border-radius:50%;background:${color};border:2.5px solid #fff;box-shadow:0 2px 8px rgba(0,0,0,0.5)"></div>
    </div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
    popupAnchor: [0, -16],
  });
}

function FitBounds({ nodes }: { nodes: NodeScore[] }) {
  const map = useMap();
  React.useEffect(() => {
    if (nodes.length === 0) return;
    const bounds = L.latLngBounds(nodes.map(n => [n.lat, n.lon] as [number, number]));
    map.fitBounds(bounds, { padding: [48, 48], maxZoom: 14 });
  }, [map, nodes]);
  return null;
}

export default function MapPage({ nodes }: Props) {
  const mapped = useMemo(() =>
    nodes.filter(n => n.lat && n.lon),
    [nodes]
  );

  const alertCount = mapped.filter(
    n => (n.mshi !== null && n.mshi < 40) || (n.msdi !== null && n.msdi > 60)
  ).length;

  return (
    <div className="h-full flex flex-col animate-fade-in">
      <div className="px-6 py-5 border-b border-bg-border flex items-center justify-between flex-shrink-0">
        <div>
          <h1 className="text-2xl font-bold text-white">Field Map</h1>
          <p className="text-gray-500 text-sm mt-1">
            Jharkhand Mining Zone · {mapped.length} nodes · pins colored by MSHI health band
          </p>
        </div>
        {alertCount > 0 && (
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-red-500/10 border border-red-500/30">
            <Zap size={14} className="text-red-400" />
            <span className="text-xs text-red-400 font-medium">{alertCount} alert{alertCount !== 1 ? 's' : ''}</span>
          </div>
        )}
      </div>

      <div className="flex-1 relative">
        <MapContainer
          center={CENTER}
          zoom={13}
          className="h-full w-full"
          zoomControl={true}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
            url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
          <FitBounds nodes={mapped} />
          {mapped.map(node => {
            const band = getHealthBand(node.mshi);
            const color = healthBandColor(band);
            const isAlert = (node.mshi !== null && node.mshi < 40) ||
                            (node.msdi !== null && node.msdi > 60);
            return (
              <Marker
                key={node.node_id}
                position={[node.lat, node.lon]}
                icon={makeMarkerIcon(color, isAlert)}
              >
                <Popup minWidth={260}>
                  <div className="space-y-3 text-sm">
                    <div>
                      <p className="font-mono text-xs text-gray-500">{node.node_id}</p>
                      <p className="font-semibold text-white text-base leading-tight">{node.label}</p>
                      <p className="text-xs text-gray-500 mt-0.5 capitalize">{node.data_source} node</p>
                    </div>

                    <div className="flex flex-wrap gap-2">
                      <span className={healthBadgeClass(band)}>
                        MSHI {node.mshi?.toFixed(1) ?? '—'}
                      </span>
                      <span className={contaminationBadgeClass(node.contamination_band)}>
                        {node.contamination_band ?? '—'}
                      </span>
                    </div>

                    <div className="grid grid-cols-2 gap-2 text-xs">
                      <div className="flex items-center gap-1.5 text-gray-400">
                        <MapPin size={11} />
                        <span>MSDI {node.msdi?.toFixed(1) ?? '—'}</span>
                        <span className="text-gray-600">({getDegradationBand(node.msdi)})</span>
                      </div>
                      <div className="flex items-center gap-1.5 text-gray-400">
                        <Droplets size={11} />
                        <span>Moisture {node.moisture?.toFixed(1) ?? '—'}%</span>
                      </div>
                      <div className="flex items-center gap-1.5 text-gray-400">
                        <Thermometer size={11} />
                        <span>pH {node.ph?.toFixed(1) ?? '—'}</span>
                      </div>
                      <div className="flex items-center gap-1.5 text-gray-400">
                        <span>EC {node.ec?.toFixed(2) ?? '—'} mS/cm</span>
                      </div>
                    </div>

                    {node.decision_text && (
                      <p className="text-xs text-gray-400 leading-relaxed border-t border-bg-border pt-2">
                        {node.decision_text}
                      </p>
                    )}
                  </div>
                </Popup>
              </Marker>
            );
          })}
        </MapContainer>

        {/* Legend overlay */}
        <div className="absolute bottom-6 left-6 z-[1000] card-sm space-y-2 pointer-events-none">
          <p className="text-xs font-medium text-gray-400 uppercase tracking-wider">Health Band</p>
          {[
            { band: 'Excellent', color: '#22d3a5' },
            { band: 'Good',      color: '#84cc16' },
            { band: 'Moderate',  color: '#f59e0b' },
            { band: 'Poor',      color: '#f97316' },
            { band: 'Critical',  color: '#ef4444' },
          ].map(({ band, color }) => (
            <div key={band} className="flex items-center gap-2 text-xs">
              <span className="w-3 h-3 rounded-full border border-white/30" style={{ background: color }} />
              <span className="text-gray-400">{band}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
