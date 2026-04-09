"""
General-purpose helpers used across the app.
"""
from datetime import datetime
from typing import Any, Dict, List


def utcnow_iso() -> str:
    return datetime.utcnow().isoformat() + "Z"


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def risk_label(score: float) -> str:
    """Convert a 0-1 risk score to Low / Moderate / High."""
    if score >= 0.7:
        return "High"
    if score >= 0.35:
        return "Moderate"
    return "Low"


def severity_emoji(severity: str) -> str:
    return {"Low": "🟢", "Moderate": "🟡", "High": "🔴"}.get(severity, "⚪")


def paginate(items: List[Any], page: int = 1, size: int = 20) -> Dict:
    total = len(items)
    start = (page - 1) * size
    end   = start + size
    return {
        "page":  page,
        "size":  size,
        "total": total,
        "pages": (total + size - 1) // size,
        "items": items[start:end],
    }
