import React from 'react';
import { SEV_COLORS, fmtDateTime } from '../utils/formatters';

const SEV_ICONS = { Low: '🟢', Moderate: '🟡', High: '🔴' };
const SEV_ORDER = { High: 0, Moderate: 1, Low: 2 };

export default function AlertPanel({ alerts }) {
  if (!alerts || alerts.length === 0) {
    return (
      <div className="card">
        <div className="card-header">🚨 Active Alerts</div>
        <div className="no-alerts">✅ No active alerts — conditions normal</div>
      </div>
    );
  }

  const sorted = [...alerts].sort(
    (a, b) => (SEV_ORDER[a.severity] ?? 9) - (SEV_ORDER[b.severity] ?? 9)
  );

  return (
    <div className="card">
      <div className="card-header">
        🚨 Active Alerts
        <span className="alert-count">{sorted.length}</span>
      </div>
      <div className="alerts-list">
        {sorted.map((a, i) => (
          <div
            key={i}
            className="alert-item"
            style={{ borderLeft: `3px solid ${SEV_COLORS[a.severity] || '#6b7280'}` }}
          >
            <div className="alert-top">
              <span className="alert-icon">{SEV_ICONS[a.severity] || '⚪'}</span>
              <span className="alert-type">{a.alert_type}</span>
              <span
                className="alert-sev"
                style={{ color: SEV_COLORS[a.severity] || '#6b7280' }}
              >
                {a.severity}
              </span>
            </div>
            <p className="alert-msg">{a.message}</p>
            <div className="alert-footer">
              <span>📍 {a.city}</span>
              <span>{fmtDateTime(a.timestamp)}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
