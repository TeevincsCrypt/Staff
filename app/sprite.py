"""The few things STAFF asks of the Sprite it runs on. Every call is a no-op elsewhere."""
import asyncio
import contextlib
import json
import os
import shutil
import socket

from . import log

ENV = shutil.which("sprite-env") or "/.sprite/bin/sprite-env"
LEASE_SECONDS = 90


def on_sprite() -> bool:
    return os.path.exists("/.sprite/api.sock")


async def run(*args: str) -> dict:
    process = await asyncio.create_subprocess_exec(
        ENV, *args, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
    out, err = await asyncio.wait_for(process.communicate(), 20)
    if process.returncode:
        raise RuntimeError((err or out).decode().strip()[:300])
    return json.loads(out or b"{}")


async def identity() -> dict:
    """Facts from the platform showing which computer did the work."""
    if not on_sprite():
        return {"platform": "local", "host": socket.gethostname(), "pid": os.getpid()}
    info = await run("info")
    return {"platform": "sprite", "sprite": info.get("name"), "ref": info.get("ref"),
            "version": info.get("version"), "host": socket.gethostname(), "pid": os.getpid()}


@contextlib.asynccontextmanager
async def keep_awake():
    """Hold short renewable leases while working; background work alone lets a Sprite sleep."""
    if not on_sprite():
        yield
        return

    async def renew():
        while True:
            try:
                await run("keep-awake", "--for", f"{LEASE_SECONDS}s")
            except Exception as exc:
                log.error("keep_awake_failed", error=str(exc))
            await asyncio.sleep(LEASE_SECONDS / 2)

    task = asyncio.create_task(renew())
    try:
        yield
    finally:
        task.cancel()
