import React from 'react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer, ReferenceLine,
} from 'recharts';

const TOOLTIP_STYLE = {
  background: '#0f172a', border: '1px solid #1e293b',
  borderRadius: 8, fontSize: 13,
};

export default function TemperatureChart({ history }) {
  if (!history || history.length === 0) {
    return (
      <div className="card">
        <div className="card-header">🌡️ Temperature History</div>
        <div className="skeleton-chart" />
      </div>
    );
  }

  const data = history.map((r, i) => ({
    name:    `T-${history.length - i}`,
    TempMax: r.temp_max,
    TempMin: r.temp_min,
    TempAvg: parseFloat(((r.temp_max + r.temp_min) / 2).toFixed(1)),
  }));

  return (
    <div className="card">
      <div className="card-header">🌡️ Temperature History (last {data.length} records)</div>
      <ResponsiveContainer width="100%" height={280}>
        <LineChart data={data} margin={{ top: 5, right: 10, left: -10, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis
            dataKey="name" tick={{ fill: '#475569', fontSize: 10 }}
            interval={Math.floor(data.length / 8)}
          />
          <YAxis tick={{ fill: '#475569', fontSize: 11 }} unit="°C" />
          <Tooltip
            contentStyle={TOOLTIP_STYLE}
            labelStyle={{ color: '#94a3b8' }}
            formatter={(v, n) => [`${v}°C`, n]}
          />
          <Legend wrapperStyle={{ fontSize: 12, color: '#94a3b8' }} />
          <ReferenceLine y={40} stroke="#ef444455" strokeDasharray="4 4" label={{ value:'Heatwave', fill:'#ef4444', fontSize:10 }} />
          <Line type="monotone" dataKey="TempMax" stroke="#f97316" strokeWidth={2} dot={false} name="Max Temp" />
          <Line type="monotone" dataKey="TempAvg" stroke="#fbbf24" strokeWidth={1.5} dot={false} strokeDasharray="4 4" name="Avg Temp" />
          <Line type="monotone" dataKey="TempMin" stroke="#38bdf8" strokeWidth={2} dot={false} name="Min Temp" />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
