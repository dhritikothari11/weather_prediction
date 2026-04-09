import React from 'react';
import { fmt1, fmtDateTime } from '../utils/formatters';

const STATS = [
  { key: 'temp_max',    label: 'Max Temp',    unit: '°C',   icon: '🌡️',  color: '#f97316' },
  { key: 'temp_min',    label: 'Min Temp',    unit: '°C',   icon: '❄️',  color: '#38bdf8' },
  { key: 'rainfall',   label: 'Rainfall',    unit: ' mm',  icon: '🌧️',  color: '#60a5fa' },
  { key: 'humidity',   label: 'Humidity',    unit: '%',    icon: '💧',  color: '#a78bfa' },
  { key: 'wind_speed', label: 'Wind Speed',  unit: ' km/h',icon: '💨',  color: '#34d399' },
  { key: 'pressure',   label: 'Pressure',    unit: ' hPa', icon: '🔵',  color: '#94a3b8' },
  { key: 'cloud_cover',label: 'Cloud Cover', unit: '%',    icon: '☁️',  color: '#cbd5e1' },
];

export default function WeatherStats({ weather }) {
  if (!weather) return <div className="skeleton-grid">{STATS.map((_,i) => <div key={i} className="skeleton-card" />)}</div>;

  return (
    <div>
      <div className="stats-meta">
        <span className="stats-city">{weather.city}{weather.state ? `, ${weather.state}` : ''}</span>
        {weather.description && <span className="stats-desc">{weather.description}</span>}
        {weather.timestamp && <span className="stats-time">{fmtDateTime(weather.timestamp)}</span>}
      </div>
      <div className="stats-grid">
        {STATS.map(s => (
          <div key={s.key} className="stat-card">
            <div className="stat-icon-wrap" style={{ background: s.color + '22', border: `1px solid ${s.color}44` }}>
              <span className="stat-icon">{s.icon}</span>
            </div>
            <div className="stat-body">
              <div className="stat-value" style={{ color: s.color }}>
                {fmt1(weather[s.key])}<span className="stat-unit">{s.unit}</span>
              </div>
              <div className="stat-label">{s.label}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
