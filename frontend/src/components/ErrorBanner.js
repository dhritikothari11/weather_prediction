import React from 'react';

export default function ErrorBanner({ message }) {
  if (!message) return null;
  return (
    <div className="error-banner">
      <span>⚠️</span>
      <span>{message}</span>
      <span style={{ marginLeft: 'auto', fontSize: 12, color: '#fca5a5' }}>
        Make sure FastAPI is running: <code>uvicorn app.main:app --reload</code>
      </span>
    </div>
  );
}
