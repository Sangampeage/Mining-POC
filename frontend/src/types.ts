// Core domain types for MineSoilIQ POC

export interface NodeScore {
  node_id: string;
  label: string;
  lat: number;
  lon: number;
  data_source: string;
  created_at: string;
  mshi: number | null;
  msdi: number | null;
  contamination_band: string | null;
  decision_text: string | null;
  last_reading_time: string | null;
  // Raw parameters from latest reading
  ph?: number;
  nitrogen?: number;
  phosphorus?: number;
  potassium?: number;
  moisture?: number;
  temperature?: number;
  ec?: number;
  weather_temp?: number | null;
  weather_rain?: number | null;
}

export interface ScoreHistory {
  node_id: string;
  timestamp: string;
  mshi: number;
  msdi: number;
  contamination_band: string;
  decision_text: string;
  ph: number;
  nitrogen: number;
  phosphorus: number;
  potassium: number;
  moisture: number;
  temperature: number;
  ec: number;
  weather_temp: number | null;
  weather_rain: number | null;
}

export type HealthBand = 'Excellent' | 'Good' | 'Moderate' | 'Poor' | 'Critical' | 'N/A';
export type ContaminationBand = 'Low' | 'Moderate' | 'High' | 'Critical';

export function getHealthBand(mshi: number | null): HealthBand {
  if (mshi === null) return 'N/A';
  if (mshi >= 81) return 'Excellent';
  if (mshi >= 61) return 'Good';
  if (mshi >= 41) return 'Moderate';
  if (mshi >= 21) return 'Poor';
  return 'Critical';
}

export function getDegradationBand(msdi: number | null): string {
  if (msdi === null) return 'N/A';
  if (msdi >= 81) return 'Critical';
  if (msdi >= 61) return 'Severe';
  if (msdi >= 41) return 'Moderate';
  if (msdi >= 21) return 'Mild';
  return 'Stable';
}

export function healthBandColor(band: HealthBand): string {
  const map: Record<string, string> = {
    'Excellent': '#22d3a5',
    'Good':      '#84cc16',
    'Moderate':  '#f59e0b',
    'Poor':      '#f97316',
    'Critical':  '#ef4444',
    'N/A':       '#6b7280',
  };
  return map[band] ?? '#6b7280';
}

export function healthBadgeClass(band: HealthBand): string {
  const map: Record<string, string> = {
    'Excellent': 'badge-excellent',
    'Good':      'badge-good',
    'Moderate':  'badge-moderate',
    'Poor':      'badge-poor',
    'Critical':  'badge-critical',
    'N/A':       'badge bg-gray-700 text-gray-400',
  };
  return map[band] ?? 'badge bg-gray-700 text-gray-400';
}

export function contaminationBadgeClass(band: string | null): string {
  const map: Record<string, string> = {
    'Low':      'badge bg-teal-500/15 text-teal-400 border border-teal-500/30',
    'Moderate': 'badge-moderate',
    'High':     'badge-poor',
    'Critical': 'badge-critical',
  };
  return band ? (map[band] ?? 'badge bg-gray-700 text-gray-400') : 'badge bg-gray-700 text-gray-400';
}

export const API_BASE = 'http://localhost:8000';
export const WS_URL  = 'ws://localhost:8000/ws/live';
