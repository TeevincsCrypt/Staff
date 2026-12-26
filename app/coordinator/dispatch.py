"""Sends structured tasks to specialist Sprites over the private network and tracks them."""
import asyncio
import time

import httpx

from .. import config, log
from ..db import Database, new_id, now
from ..models import TaskRequest, TaskState


class StepFailed(Exception):
    pass


class Dispatcher:
    """A step that already completed is never run again, so an interrupted job resumes where it stopped."""

    def __init__(self, db: Database, peers: dict, client: httpx.AsyncClient | None = None, poll: float = 1.5):
        self.db, self.peers, self.poll = db, peers, poll
        self.client = client or httpx.AsyncClient(timeout=httpx.Timeout(75, connect=65))  # A cold Sprite may need to start.

    async def _call(self, worker: str, method: str, path: str, **kwargs) -> dict:
        peer = self.peers.get(worker)
        if not peer:
            raise StepFailed(f"The {worker} Sprite has not been set up.")
        response = await self.client.request(
            method, peer["url"] + path, headers={"Authorization": f"Bearer {peer['token']}"}, **kwargs)
        response.raise_for_status()
        return response.json()

    async def health(self, worker: str) -> dict:
        return await self._call(worker, "GET", "/health")

    def begin(self, job_id: str, step: str, worker: str, kind: str, objective: str) -> dict:
        row = self.db.one("SELECT * FROM tasks WHERE job_id = ? AND step = ?", job_id, step)
        if not row:
            self.db.insert("tasks", id=new_id("tsk"), job_id=job_id, step=step, worker=worker, kind=kind,
                           objective=objective, state=TaskState.PENDING, created_at=now())
            row = self.db.one("SELECT * FROM tasks WHERE job_id = ? AND step = ?", job_id, step)
        return row

    async def run(self, job_id: str, step: str, worker: str, kind: str, objective: str, payload: dict) -> dict:
        task = self.begin(job_id, step, worker, kind, objective)
        if task["state"] == TaskState.COMPLETED:
            return task["result"]
        limits, error = config.settings()["tasks"], "The task did not run."
        name = config.agents()[worker]["name"]
        label = {"research": "the research", "draft": "the writing", "factcheck": "the fact-check"}.get(kind, kind)
        for attempt in range(task["attempts"] + 1, task["attempts"] + limits["max_attempts"] + 1):
            self.db.update("tasks", task["id"], state=TaskState.RUNNING, attempts=attempt, started_at=now(), error=None)
            self.db.event("dispatched", f"Coordinator assigned {label} to {name}" + (f" (attempt {attempt})" if attempt > 1 else ""),
                          job_id, data={"task_id": task["id"], "worker": worker})
            retryable = True
            try:
                request = TaskRequest(task_id=task["id"], attempt=attempt, job_id=job_id, kind=kind,
                                      objective=objective, payload=payload)
                accepted = await self._call(worker, "POST", "/tasks", json=request.model_dump())
                self.db.update("tasks", task["id"], runner=accepted["runner"])
                outcome = await self._wait(worker, accepted["key"], limits["timeout_seconds"])
                if outcome["state"] == TaskState.COMPLETED:
                    self.db.update("tasks", task["id"], state=TaskState.COMPLETED, result=outcome["result"], finished_at=now())
                    self.db.event("task_completed", f"{name} finished {label}", job_id, agent=worker,
                                  data={"task_id": task["id"], "runner": accepted["runner"]})
                    return outcome["result"]
                error, retryable = outcome["error"], bool(outcome["retryable"])
            except httpx.HTTPStatusError as exc:
                error, retryable = f"{name} refused the task ({exc.response.status_code}).", exc.response.status_code >= 500
            except httpx.HTTPError as exc:
                error = f"Could not reach the {name} Sprite ({type(exc).__name__})."
            except TimeoutError:
                error, retryable = f"{name} did not finish within {limits['timeout_seconds']} seconds.", False
            log.error("task_attempt_failed", worker=worker, kind=kind, attempt=attempt, error=error)
            if not retryable:
                break
            await asyncio.sleep(self.poll)
        self.db.update("tasks", task["id"], state=TaskState.FAILED, error=error, finished_at=now())
        self.db.event("task_failed", f"{name} could not finish {label}: {error}", job_id, agent=worker)
        raise StepFailed(error)

    async def _wait(self, worker: str, key: str, timeout: float) -> dict:
        deadline, misses = time.monotonic() + timeout, 0
        while time.monotonic() < deadline:
            await asyncio.sleep(self.poll)
            try:
                outcome = await self._call(worker, "GET", f"/tasks/{key}")
                misses = 0
            except httpx.HTTPStatusError:
                raise
            except httpx.HTTPError:
                misses += 1
                if misses >= 5:
                    raise
                continue
            if outcome["state"] != TaskState.RUNNING:
                return outcome
        raise TimeoutError
