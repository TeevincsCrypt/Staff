"""Configuration: committed YAML plus an uncommitted per-Sprite local.json."""
import json
import os
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(os.environ.get("STAFF_HOME", Path(__file__).resolve().parent.parent))


def state_dir() -> Path:
    path = Path(os.environ.get("STAFF_STATE", ROOT / "storage"))
    path.mkdir(parents=True, exist_ok=True)
    return path


@lru_cache
def load_yaml(name: str) -> dict:
    return yaml.safe_load((ROOT / "config" / f"{name}.yaml").read_text())


def settings() -> dict:
    return load_yaml("staff")


def agents() -> dict:
    return load_yaml("agents")["agents"]


def prompt(name: str) -> str:
    folder = ROOT / "prompts"
    return (folder / "shared.md").read_text() + "\n\n" + (folder / name).read_text()


def local() -> dict:
    path = state_dir() / "local.json"
    return json.loads(path.read_text()) if path.exists() else {}


def save_local(values: dict) -> None:
    path = state_dir() / "local.json"
    tmp = path.with_suffix(".tmp")
    tmp.touch(mode=0o600)
    tmp.write_text(json.dumps({**local(), **values}, indent=2))
    tmp.replace(path)


def role() -> str:
    return os.environ.get("STAFF_ROLE") or local().get("role", "unassigned")


def mode() -> str:
    """'live' uses real connectors. 'demo' uses labelled sample data and never leaves the machine."""
    value = os.environ.get("STAFF_MODE") or local().get("mode", "live")
    return "demo" if value == "demo" else "live"
