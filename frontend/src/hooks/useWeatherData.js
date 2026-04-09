import { useState, useCallback, useEffect } from 'react';
import { api } from '../utils/api';

export function useWeatherData(city) {
  const [state, setState] = useState({
    weather:    null,
    prediction: null,
    risk:       null,
    alerts:     [],
    history:    [],
    metrics:    null,
    loading:    false,
    error:      '',
    lastUpdated: '',
  });

  const fetchAll = useCallback(async () => {
    setState(s => ({ ...s, loading: true, error: '' }));
    try {
      const [w, p, r, a, h, m] = await Promise.allSettled([
        api.currentWeather(city),
        api.predict(city),
        api.riskAnalysis(city),
        api.alerts(city),
        api.history(48),
        api.modelMetrics(),
      ]);

      setState(s => ({
        ...s,
        loading:     false,
        lastUpdated: new Date().toLocaleTimeString(),
        weather:     w.status === 'fulfilled' && w.value.status === 'ok' ? w.value.data : s.weather,
        prediction:  p.status === 'fulfilled' && p.value.status === 'ok' ? p.value.data : s.prediction,
        risk:        r.status === 'fulfilled' && r.value.status === 'ok' ? r.value.data : s.risk,
        alerts:      a.status === 'fulfilled' && a.value.status === 'ok' ? a.value.alerts : s.alerts,
        history:     h.status === 'fulfilled' && h.value.status === 'ok' ? h.value.data  : s.history,
        metrics:     m.status === 'fulfilled' && m.value.status === 'ok' ? m.value.data  : s.metrics,
        error:       w.status === 'rejected' ? 'Cannot reach backend. Is FastAPI running on port 8000?' : '',
      }));
    } catch (e) {
      setState(s => ({ ...s, loading: false, error: e.message }));
    }
  }, [city]);

  // Fetch on city change
  useEffect(() => { fetchAll(); }, [fetchAll]);

  // Auto-refresh every 60s
  useEffect(() => {
    const id = setInterval(fetchAll, 60_000);
    return () => clearInterval(id);
  }, [fetchAll]);

  return { ...state, fetchAll };
}
