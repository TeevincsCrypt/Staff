"""Structured JSON logs with a job correlation ID on every line."""
import json
import logging
import logging.handlers
import sys
from contextvars import ContextVar
from datetime import datetime, timezone

from . import config

job_id_var: ContextVar[str] = ContextVar("job_id", default="")


class JsonFormatter(logging.Formatter):
    def format(self, record):
        entry = {
            "at": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "role": config.role(),
            "mode": config.mode(),
            "job_id": job_id_var.get(),
            "event": record.getMessage(),
            **getattr(record, "fields", {}),
        }
        if record.exc_info:
            entry["error"] = self.formatException(record.exc_info)
        return json.dumps(entry, default=str)


def setup() -> None:
    folder = config.state_dir() / "logs"
    folder.mkdir(exist_ok=True)
    root = logging.getLogger("staff")
    if root.handlers:
        return
    root.setLevel(logging.INFO)
    file = logging.handlers.RotatingFileHandler(folder / "staff.jsonl", maxBytes=2_000_000, backupCount=3)
    for handler in (logging.StreamHandler(sys.stdout), file):
        handler.setFormatter(JsonFormatter())
        root.addHandler(handler)


def info(event: str, **fields) -> None:
    logging.getLogger("staff").info(event, extra={"fields": fields})


def error(event: str, exc_info=False, **fields) -> None:
    logging.getLogger("staff").error(event, extra={"fields": fields}, exc_info=exc_info)
