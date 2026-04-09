const BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

async function apiFetch(path) {
  const res = await fetch(`${BASE}${path}`);
  if (!res.ok) throw new Error(`API error ${res.status}: ${path}`);
  return res.json();
}

export const api = {
  currentWeather: (city) => apiFetch(`/weather/current?city=${encodeURIComponent(city)}`),
  predict:        (city) => apiFetch(`/weather/predict?city=${encodeURIComponent(city)}`),
  riskAnalysis:   (city) => apiFetch(`/risk-analysis?city=${encodeURIComponent(city)}`),
  alerts:         (city) => apiFetch(`/alerts?city=${encodeURIComponent(city)}`),
  history:        (limit = 48) => apiFetch(`/history?limit=${limit}`),
  modelMetrics:   ()     => apiFetch('/model-metrics'),
};
