import React from 'react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine, Cell,
} from 'recharts';

const HEAVY_RAIN = 64.5;

const TOOLTIP_STYLE = {
  background: '#0f172a', border: '1px solid #1e293b',
  borderRadius: 8, fontSize: 13,
};

export default function RainfallChart({ history }) {
  if (!history || history.length === 0) {
    return (
      <div className="card">
        <div className="card-header">🌧️ Rainfall History</div>
        <div className="skeleton-chart" />
      </div>
    );
  }

  const data = history.map((r, i) => ({
    name:     `T-${history.length - i}`,
    Rainfall: parseFloat((r.rainfall || 0).toFixed(1)),
    heavy:    r.rainfall > HEAVY_RAIN,
  }));

  return (
    <div className="card">
      <div className="card-header">🌧️ Rainfall History (mm)</div>
      <ResponsiveContainer width="100%" height={260}>
        <BarChart data={data} margin={{ top: 5, right: 10, left: -10, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis
            dataKey="name" tick={{ fill: '#475569', fontSize: 10 }}
            interval={Math.floor(data.length / 8)}
          />
          <YAxis tick={{ fill: '#475569', fontSize: 11 }} unit=" mm" />
          <Tooltip
            contentStyle={TOOLTIP_STYLE}
            labelStyle={{ color: '#94a3b8' }}
            formatter={v => [`${v} mm`, 'Rainfall']}
          />
          <ReferenceLine
            y={HEAVY_RAIN} stroke="#ef4444"
            strokeDasharray="4 4"
            label={{ value: 'Heavy Rain', fill: '#ef4444', fontSize: 10, position: 'insideTopRight' }}
          />
          <Bar dataKey="Rainfall" radius={[3, 3, 0, 0]} maxBarSize={20}>
            {data.map((entry, index) => (
              <Cell
                key={index}
                fill={entry.heavy ? '#ef4444' : '#38bdf8'}
                fillOpacity={entry.heavy ? 0.9 : 0.7}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
      <p className="chart-note">🔴 Red bars = Heavy Rainfall (&gt;64.5 mm, IMD threshold)</p>
    </div>
  );
}
