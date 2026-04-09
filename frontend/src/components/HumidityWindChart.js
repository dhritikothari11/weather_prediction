import React from 'react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer,
} from 'recharts';

const TOOLTIP_STYLE = {
  background: '#0f172a', border: '1px solid #1e293b',
  borderRadius: 8, fontSize: 13,
};

export default function HumidityWindChart({ history }) {
  if (!history || history.length === 0) {
    return (
      <div className="card">
        <div className="card-header">💧 Humidity &amp; Wind</div>
        <div className="skeleton-chart" />
      </div>
    );
  }

  const data = history.map((r, i) => ({
    name:      `T-${history.length - i}`,
    Humidity:  parseFloat((r.humidity  || 0).toFixed(1)),
    WindSpeed: parseFloat((r.wind_speed || 0).toFixed(1)),
    Pressure:  parseFloat((r.pressure   || 0).toFixed(1)),
  }));

  return (
    <div className="card">
      <div className="card-header">💧 Humidity &amp; Wind Speed</div>
      <ResponsiveContainer width="100%" height={260}>
        <LineChart data={data} margin={{ top: 5, right: 10, left: -10, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis
            dataKey="name" tick={{ fill: '#475569', fontSize: 10 }}
            interval={Math.floor(data.length / 8)}
          />
          <YAxis
            yAxisId="left"
            tick={{ fill: '#475569', fontSize: 11 }}
            unit="%"
            domain={[0, 100]}
          />
          <YAxis
            yAxisId="right"
            orientation="right"
            tick={{ fill: '#475569', fontSize: 11 }}
            unit=" km/h"
          />
          <Tooltip
            contentStyle={TOOLTIP_STYLE}
            labelStyle={{ color: '#94a3b8' }}
          />
          <Legend wrapperStyle={{ fontSize: 12, color: '#94a3b8' }} />
          <Line
            yAxisId="left"
            type="monotone"
            dataKey="Humidity"
            stroke="#a78bfa"
            strokeWidth={2}
            dot={false}
            name="Humidity %"
          />
          <Line
            yAxisId="right"
            type="monotone"
            dataKey="WindSpeed"
            stroke="#34d399"
            strokeWidth={2}
            dot={false}
            name="Wind km/h"
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
