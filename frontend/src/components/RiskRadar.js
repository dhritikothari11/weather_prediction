import React from 'react';
import {
  RadarChart, Radar, PolarGrid, PolarAngleAxis,
  PolarRadiusAxis, Tooltip, ResponsiveContainer,
} from 'recharts';
import { RISK_COLORS } from '../utils/formatters';

function OverallBadge({ level }) {
  return (
    <div className="overall-badge" style={{ borderColor: RISK_COLORS[level] || '#6b7280' }}>
      <span style={{ color: RISK_COLORS[level] || '#6b7280', fontWeight: 800 }}>
        {level} Risk
      </span>
      <span className="overall-sub">Overall Assessment</span>
    </div>
  );
}

export default function RiskRadar({ risk }) {
  if (!risk) return <div className="card" style={{ height: 300 }}><div className="skeleton-chart" /></div>;

  const data = [
    { subject: 'Flood',    score: Math.round(risk.flood_score    * 100) },
    { subject: 'Heatwave', score: Math.round(risk.heatwave_score * 100) },
    { subject: 'Storm',    score: Math.round(risk.storm_score    * 100) },
  ];

  return (
    <div className="card">
      <div className="card-header">📊 Risk Analysis</div>
      <ResponsiveContainer width="100%" height={220}>
        <RadarChart data={data} margin={{ top: 10, right: 20, bottom: 10, left: 20 }}>
          <PolarGrid stroke="#1e293b" />
          <PolarAngleAxis dataKey="subject" tick={{ fill: '#94a3b8', fontSize: 13, fontWeight: 600 }} />
          <PolarRadiusAxis domain={[0, 100]} tick={{ fill: '#475569', fontSize: 10 }} />
          <Radar
            name="Risk %"
            dataKey="score"
            stroke="#38bdf8"
            fill="#38bdf8"
            fillOpacity={0.25}
            strokeWidth={2}
          />
          <Tooltip
            formatter={v => [`${v}%`, 'Risk Score']}
            contentStyle={{ background: '#0f172a', border: '1px solid #1e293b', borderRadius: 8 }}
            labelStyle={{ color: '#94a3b8' }}
          />
        </RadarChart>
      </ResponsiveContainer>
      <OverallBadge level={risk.overall_risk} />
    </div>
  );
}
