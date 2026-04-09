import React from 'react';
import { RISK_COLORS, PRED_ICONS } from '../utils/formatters';

function RiskBadge({ level }) {
  return (
    <span className="risk-badge" style={{
      background: (RISK_COLORS[level] || '#6b7280') + '22',
      color:      RISK_COLORS[level] || '#6b7280',
      border:     `1px solid ${(RISK_COLORS[level] || '#6b7280')}55`,
    }}>
      {level}
    </span>
  );
}

export default function PredictionCard({ prediction }) {
  if (!prediction) return (
    <div className="card card-prediction skeleton-prediction">
      <div className="skeleton-line w60" />
      <div className="skeleton-line w40" style={{marginTop:8}} />
      <div className="skeleton-line w80" style={{marginTop:16}} />
    </div>
  );

  const icon = PRED_ICONS[prediction.prediction] || '🌤';
  const conf = prediction.confidence;
  const confColor = conf >= 80 ? '#22c55e' : conf >= 60 ? '#f59e0b' : '#ef4444';

  return (
    <div className="card card-prediction">
      <div className="pred-header">
        <span className="pred-emoji">{icon}</span>
        <div>
          <div className="pred-event">{prediction.prediction}</div>
          <div className="pred-city">📍 {prediction.city}</div>
        </div>
      </div>

      {/* Confidence bar */}
      <div className="conf-wrap">
        <div className="conf-label">
          <span>Model Confidence</span>
          <span style={{ color: confColor, fontWeight: 700 }}>{conf}%</span>
        </div>
        <div className="conf-track">
          <div
            className="conf-fill"
            style={{ width: `${conf}%`, background: confColor }}
          />
        </div>
      </div>

      {/* Risk levels */}
      <div className="risk-grid">
        <div className="risk-item">
          <span className="risk-label">🌊 Flood</span>
          <RiskBadge level={prediction.flood_risk} />
        </div>
        <div className="risk-item">
          <span className="risk-label">🔥 Heatwave</span>
          <RiskBadge level={prediction.heatwave_risk} />
        </div>
        <div className="risk-item">
          <span className="risk-label">⛈ Storm</span>
          <RiskBadge level={prediction.storm_risk} />
        </div>
      </div>
    </div>
  );
}
