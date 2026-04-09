"""Redis client — thin wrapper to allow late initialisation."""
from app.services.session import init_redis  # re-export

__all__ = ["init_redis"]
