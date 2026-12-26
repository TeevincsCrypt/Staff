"""Starts the service that matches this Sprite's role."""
from . import config


def create():
    role = config.role()
    if role == "coordinator":
        from .coordinator.api import create_app
        return create_app()
    if role in ("researcher", "editor"):
        from .workers.server import from_config
        return from_config()
    raise SystemExit("This Sprite has no role yet. Run scripts/provision.sh, or set STAFF_ROLE.")
