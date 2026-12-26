"""The private HTTP service on each specialist Sprite.

It accepts only the task kinds for its own role. A platform service grant decides which
Sprite can connect at all; the per-worker token is a second lock.
"""
import asyncio
import hmac
import json

from fastapi import Depends, FastAPI, Header, HTTPException

from .. import config, log, sprite
from ..connectors.gateway import ConnectorError
from ..connectors.registry import Registry
from ..db import Database, now
from ..log import job_id_var
from ..models import TaskRequest, TaskState
from . import editor, researcher
from .researcher import TaskError

HANDLERS = {"researcher": researcher.HANDLERS, "editor": editor.HANDLERS}


def create_worker(role: str, *, token: str, db: Database | None = None, registry: Registry | None = None) -> FastAPI:
    log.setup()
    db = db or Database()
    registry = registry or Registry(role)
    handlers = HANDLERS[role]
    app = FastAPI(title=f"STAFF {role}", docs_url=None, redoc_url=None, openapi_url=None)
    running: set[asyncio.Task] = set()

    # Work interrupted by a restart must be reported as failed, never left looking alive.
    with db.tx() as c:
        c.execute("UPDATE worker_tasks SET state = 'FAILED', error = 'The worker restarted during this task.', "
                  "retryable = 1, finished_at = ? WHERE state = 'RUNNING'", (now(),))

    def authorize(authorization: str = Header("")):
        if not token or not hmac.compare_digest(authorization.encode(), f"Bearer {token}".encode()):
            raise HTTPException(401, "Unknown caller")

    async def execute(task: TaskRequest, key: str):
        job_id_var.set(task.job_id)
        log.info("task_started", task_id=task.task_id, kind=task.kind, attempt=task.attempt)
        done = {"state": TaskState.FAILED, "finished_at": None}
        try:
            async with sprite.keep_awake():
                done |= {"result": await handlers[task.kind](task, registry), "state": TaskState.COMPLETED}
        except (ConnectorError, TaskError) as exc:
            done |= {"error": str(exc), "retryable": int(exc.retryable)}
        except Exception as exc:
            log.error("task_crashed", exc_info=True, task_id=task.task_id)
            done |= {"error": f"Unexpected {type(exc).__name__} in the {role}.", "retryable": 0}
        db.update("worker_tasks", key, **{**done, "finished_at": now()})
        log.info("task_finished", task_id=task.task_id, state=done["state"], error=done.get("error"))

    @app.get("/health")
    async def health(_=Depends(authorize)):
        return {"role": role, "mode": registry.mode, "runner": await sprite.identity(),
                "connectors": await registry.health()}

    @app.post("/tasks", status_code=202)
    async def submit(task: TaskRequest, _=Depends(authorize)):
        if task.kind not in handlers:
            raise HTTPException(403, f"The {role} does not do {task.kind} work.")
        key = f"{task.task_id}:{task.attempt}"
        # Submitting the same attempt twice returns the first one instead of doing the work again.
        if not db.one("SELECT key FROM worker_tasks WHERE key = ?", key):
            db.insert("worker_tasks", key=key, state=TaskState.RUNNING, started_at=now())
            job = asyncio.create_task(execute(task, key))
            running.add(job)
            job.add_done_callback(running.discard)
        return {"key": key, "runner": await sprite.identity()}

    @app.get("/tasks/{key}")
    async def status(key: str, _=Depends(authorize)):
        row = db.one("SELECT * FROM worker_tasks WHERE key = ?", key)
        if not row:
            raise HTTPException(404, "Unknown task")
        return json.loads(json.dumps(row))

    return app


def from_config() -> FastAPI:
    return create_worker(config.role(), token=config.local().get("worker_token", ""))
