"""Keeps the Coordinator's Fly automation in step with the briefing settings.

`scripts/provision.sh` creates the automation after forking, on the Coordinator only, because
forks copy the automations saved in a checkpoint.
"""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from . import config, sprite


def cron(time: str) -> str:
    hour, minute = time.split(":")
    return f"{int(minute)} {int(hour)} * * *"


def cron_utc(time: str, timezone: str, today: datetime | None = None) -> str:
    today = today or datetime.now(ZoneInfo(timezone))
    hour, minute = map(int, time.split(":"))
    offset = today.replace(hour=12, tzinfo=ZoneInfo(timezone)).utcoffset() or timedelta()
    moved = datetime(2026, 1, 2, hour, minute) - offset
    return f"{moved.minute} {moved.hour} * * *"


def _data(answer: dict) -> dict:
    return answer.get("data") or answer.get("automation") or answer


async def status() -> dict:
    name = config.settings()["briefing"]["automation"]
    if not sprite.on_sprite():
        return {"installed": False, "detail": "Schedules run only on a Fly.io Sprite."}
    try:
        a = _data(await sprite.run("automation", "get", name))
    except (RuntimeError, TimeoutError) as exc:
        return {"installed": False, "detail": str(exc)}
    return {"installed": True, "enabled": a.get("enabled"), "cron": a["when"]["expression"],
            "timezone": a["when"].get("timezone") or "UTC", "next_run_at": a.get("next_run_at") if a.get("enabled") else None,
            "last_triggered_at": a.get("last_triggered_at"), "last_exit_code": a.get("last_exit_code")}


async def apply(briefing: dict) -> dict:
    """The in-Sprite CLI cannot set a time zone. If the schedule is not already in the chosen
    zone after an update, the equivalent UTC time is stored instead."""
    if not sprite.on_sprite():
        return await status()
    name = config.settings()["briefing"]["automation"]
    current = await status()
    if not current["installed"]:
        await sprite.run("automation", "create", name, "--cron", cron_utc(briefing["time"], briefing["timezone"]),
                         "--exec", "--timeout", "900", "--after", "sleep_if_woken", "--",
                         str(config.ROOT / "bin" / "staff"), "daily-brief")
    else:
        await sprite.run("automation", "update", name, "--cron", cron(briefing["time"]))
        if (await status())["timezone"] != briefing["timezone"]:
            await sprite.run("automation", "update", name, "--cron", cron_utc(briefing["time"], briefing["timezone"]))
    await sprite.run("automation", "resume" if briefing["enabled"] else "pause", name)
    return await status()
