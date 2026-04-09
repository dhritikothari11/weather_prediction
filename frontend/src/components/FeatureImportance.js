import React from 'react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Cell,
} from 'recharts';

const TOOLTIP_STYLE = {
  background: '#0f172a', border: '1px solid #1e293b',
  borderRadius: 8, fontSize: 13,
};

const GRADIENT_COLORS = [
  '#38bdf8', '#60a5fa', '#818cf8', '#a78bfa',
  '#c084fc', '#e879f9', '#f472b6', '#fb7185',
  '#f97316', '#fbbf24',
];

export default function FeatureImportance({ prediction }) {
  if (!prediction || !prediction.features_used) {
    return (
      <div className="card">
        <div className="card-header">🔬 Feature Values (Current Prediction)</div>
        <div className="no-alerts" style={{ color: '#64748b' }}>
          No prediction data available yet.
        </div>
      </div>
    );
  }

  // Show top 10 features by absolute value
  const features = Object.entries(prediction.features_used)
    .map(([k, v]) => ({ name: k.replace(/_/g, ' '), value: parseFloat(v.toFixed(3)) }))
    .sort((a, b) => Math.abs(b.value) - Math.abs(a.value))
    .slice(0, 10);

  return (
    <div className="card">
      <div className="card-header">🔬 Top Feature Values — Current Prediction</div>
      <ResponsiveContainer width="100%" height={280}>
        <BarChart
          data={features}
          layout="vertical"
          margin={{ top: 5, right: 20, left: 10, bottom: 5 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" horizontal={false} />
          <XAxis type="number" tick={{ fill: '#475569', fontSize: 11 }} />
          <YAxis
            type="category"
            dataKey="name"
            tick={{ fill: '#94a3b8', fontSize: 11 }}
            width={130}
          />
          <Tooltip
            contentStyle={TOOLTIP_STYLE}
            labelStyle={{ color: '#94a3b8' }}
            formatter={v => [v, 'Scaled Value']}
          />
          <Bar dataKey="value" radius={[0, 4, 4, 0]} maxBarSize={16}>
            {features.map((_, i) => (
              <Cell key={i} fill={GRADIENT_COLORS[i % GRADIENT_COLORS.length]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
      <p className="chart-note">Values after StandardScaler transformation</p>
    </div>
  );
}
