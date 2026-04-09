import React, { useState } from 'react';
import Header            from './components/Header';
import WeatherStats      from './components/WeatherStats';
import PredictionCard    from './components/PredictionCard';
import RiskRadar         from './components/RiskRadar';
import AlertPanel        from './components/AlertPanel';
import TemperatureChart  from './components/TemperatureChart';
import RainfallChart     from './components/RainfallChart';
import HumidityWindChart from './components/HumidityWindChart';
import ModelMetrics      from './components/ModelMetrics';
import FeatureImportance from './components/FeatureImportance';
import ErrorBanner       from './components/ErrorBanner';
import { useWeatherData } from './hooks/useWeatherData';
import './App.css';

export default function App() {
  const [city, setCity] = useState('Mumbai');
  const {
    weather, prediction, risk, alerts,
    history, metrics, loading, error,
    lastUpdated, fetchAll,
  } = useWeatherData(city);

  return (
    <div className="app">
      <Header
        city={city}
        onCityChange={setCity}
        onRefresh={fetchAll}
        loading={loading}
        lastUpdated={lastUpdated}
      />

      <ErrorBanner message={error} />

      <main className="main">

        {/* ── Row 1: Current Weather ── */}
        <section className="section">
          <div className="section-label">📡 Current Conditions</div>
          <WeatherStats weather={weather} />
        </section>

        {/* ── Row 2: Prediction + Risk ── */}
        <div className="two-col">
          <section className="section">
            <div className="section-label">🤖 ML Prediction</div>
            <PredictionCard prediction={prediction} />
          </section>
          <section className="section">
            <div className="section-label">📊 Risk Radar</div>
            <RiskRadar risk={risk} />
          </section>
        </div>

        {/* ── Row 3: Alerts ── */}
        <section className="section">
          <div className="section-label">🚨 Alerts</div>
          <AlertPanel alerts={alerts} />
        </section>

        {/* ── Row 4: Temperature Chart ── */}
        <section className="section">
          <TemperatureChart history={history} />
        </section>

        {/* ── Row 5: Rainfall + Humidity/Wind ── */}
        <div className="two-col">
          <section className="section">
            <RainfallChart history={history} />
          </section>
          <section className="section">
            <HumidityWindChart history={history} />
          </section>
        </div>

        {/* ── Row 6: Feature values + Model metrics ── */}
        <div className="two-col">
          <section className="section">
            <FeatureImportance prediction={prediction} />
          </section>
          <section className="section">
            <ModelMetrics metrics={metrics} />
          </section>
        </div>

      </main>

      <footer className="footer">
        <span>WeatherSense AI</span>
        <span className="footer-sep">·</span>
        <span>Indian Extreme Weather Prediction System</span>
        <span className="footer-sep">·</span>
        <span>FastAPI + XGBoost + RandomForest + React</span>
        <span className="footer-sep">·</span>
        <span>IMD Thresholds</span>
      </footer>
    </div>
  );
}
