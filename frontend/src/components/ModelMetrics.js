import React from 'react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer, Cell,
} from 'recharts';

const METRIC_COLORS = {
  accuracy:  '#38bdf8',
  f1:        '#a78bfa',
  precision: '#f97316',
  recall:    '#34d399',
  roc_auc:   '#fb7185',
};

const TOOLTIP_STYLE = {
  background: '#0f172a', border: '1px solid #1e293b',
  borderRadius: 8, fontSize: 13,
};

function MetricPill({ label, value, color }) {
  return (
    <div className="metric-pill" style={{ borderColor: color + '55' }}>
      <span className="metric-pill-val" style={{ color }}>{(value * 100).toFixed(1)}%</span>
      <span className="metric-pill-label">{label}</span>
    </div>
  );
}

export default function ModelMetrics({ metrics }) {
  if (!metrics) {
    return (
      <div className="card">
        <div className="card-header">📈 Model Evaluation</div>
        <div className="no-alerts" style={{ color: '#64748b' }}>
          ⚙️ Train the model first: <code>python -m app.training.train</code>
        </div>
      </div>
    );
  }

  const best = metrics.best_model;
  const rf   = metrics.RandomForest;
  const xgb  = metrics.XGBoost;

  const chartData = [
    { name: 'RandomForest', ...rf },
    { name: 'XGBoost',      ...xgb },
  ];

  const bestMetrics = best === 'XGBoost' ? xgb : rf;

  return (
    <div className="card">
      <div className="card-header">
        📈 Model Evaluation
        <span className="best-badge">🏆 Best: {best}</span>
      </div>

      {/* Best model summary pills */}
      <div className="metric-pills">
        {Object.keys(METRIC_COLORS).map(k => (
          <MetricPill
            key={k}
            label={k.replace('_', ' ').replace(/\b\w/g, c => c.toUpperCase())}
            value={bestMetrics[k] || 0}
            color={METRIC_COLORS[k]}
          />
        ))}
      </div>

      {/* Comparison bar chart */}
      <ResponsiveContainer width="100%" height={220}>
        <BarChart
          data={chartData}
          layout="vertical"
          margin={{ top: 5, right: 20, left: 10, bottom: 5 }}
          barCategoryGap="30%"
        >
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" horizontal={false} />
          <XAxis
            type="number"
            domain={[0, 1]}
            tick={{ fill: '#475569', fontSize: 11 }}
            tickFormatter={v => `${(v * 100).toFixed(0)}%`}
          />
          <YAxis
            type="category"
            dataKey="name"
            tick={{ fill: '#94a3b8', fontSize: 12 }}
            width={110}
          />
          <Tooltip
            contentStyle={TOOLTIP_STYLE}
            labelStyle={{ color: '#94a3b8' }}
            formatter={v => [`${(v * 100).toFixed(2)}%`]}
          />
          <Legend wrapperStyle={{ fontSize: 12, color: '#94a3b8', paddingTop: 8 }} />
          {Object.entries(METRIC_COLORS).map(([key, color]) => (
            <Bar key={key} dataKey={key} fill={color} radius={[0, 4, 4, 0]} maxBarSize={14} />
          ))}
        </BarChart>
      </ResponsiveContainer>

      <p className="chart-note">
        Models trained with GridSearchCV · 3-fold StratifiedKFold cross-validation
      </p>
    </div>
  );
}
