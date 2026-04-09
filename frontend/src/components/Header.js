import React from 'react';
import { CITIES } from '../utils/formatters';

export default function Header({ city, onCityChange, onRefresh, loading, lastUpdated }) {
  return (
    <header className="header">
      <div className="header-brand">
        <span className="header-logo">🌩</span>
        <div>
          <h1 className="header-title">WeatherSense AI</h1>
          <p className="header-sub">Extreme Weather Prediction &amp; Risk Intelligence · India</p>
        </div>
      </div>

      <div className="header-controls">
        <div className="city-wrapper">
          <span className="city-pin">📍</span>
          <select
            className="city-select"
            value={city}
            onChange={e => onCityChange(e.target.value)}
          >
            {CITIES.map(c => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>

        <button className="btn-refresh" onClick={onRefresh} disabled={loading}>
          {loading
            ? <><span className="spinner" /> Updating…</>
            : <><span>🔄</span> Refresh</>}
        </button>

        {lastUpdated && (
          <span className="last-updated">⏱ {lastUpdated}</span>
        )}
      </div>
    </header>
  );
}
