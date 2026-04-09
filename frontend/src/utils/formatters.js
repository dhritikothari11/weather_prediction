export const CITIES = [
  'Mumbai','Delhi','Chennai','Kolkata','Bengaluru',
  'Hyderabad','Ahmedabad','Pune','Jaipur','Lucknow',
];

export const RISK_COLORS = { Low: '#22c55e', Moderate: '#f59e0b', High: '#ef4444' };
export const SEV_COLORS  = { Low: '#22c55e', Moderate: '#f59e0b', High: '#ef4444' };

export const PRED_ICONS = {
  'Normal':          '✅',
  'Heavy Rainfall':  '🌧️',
  'Heatwave':        '🔥',
  'Storm Risk':      '⛈️',
  'High Wind Event': '💨',
};

export function fmt1(v)  { return typeof v === 'number' ? v.toFixed(1) : '—'; }
export function fmt2(v)  { return typeof v === 'number' ? v.toFixed(2) : '—'; }
export function fmtPct(v){ return typeof v === 'number' ? `${v.toFixed(1)}%` : '—'; }

export function fmtTime(iso) {
  if (!iso) return '';
  return new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

export function fmtDateTime(iso) {
  if (!iso) return '';
  return new Date(iso).toLocaleString([], {
    month: 'short', day: 'numeric',
    hour: '2-digit', minute: '2-digit',
  });
}
