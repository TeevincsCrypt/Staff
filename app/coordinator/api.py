"""The Coordinator's HTTP API and dashboard."""
import asyncio
import re
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .. import config, log, scheduler, sprite
from ..approvals.service import ApprovalError
from ..connectors.registry import Registry
from ..db import Database, now
from ..models import ApprovalState, JobState
from . import auth, preferences
from .dispatch import Dispatcher, StepFailed
from .pipeline import Coordinator


class NewJob(BaseModel):
    request: str = Field(min_length=8, max_length=4000)


class Rejection(BaseModel):
    reason: str | None = Field(None, max_length=500)


class Login(BaseModel):
    password: str = Field(max_length=200)


def create_app(db: Database | None = None, registry: Registry | None = None, peers: dict | None = None,
               client: httpx.AsyncClient | None = None, poll: float = 1.5) -> FastAPI:
    log.setup()
    db = db or Database()
    registry = registry or Registry("coordinator")
    dispatcher = Dispatcher(db, peers if peers is not None else config.local().get("workers", {}), client, poll)
    staff = Coordinator(db, registry, dispatcher)

    @asynccontextmanager
    async def lifespan(_):
        staff.resume()
        yield

    app = FastAPI(title="STAFF", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.state.staff = staff

    @app.middleware("http")
    async def headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
        response.headers["Referrer-Policy"] = "no-referrer"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        elif request.url.path.startswith("/_next/static/") and response.status_code == 200:
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"  # Names change with content.
        else:
            response.headers["Cache-Control"] = "no-cache"  # Browsers must ask before reusing a page.
        return response

    @app.exception_handler(ApprovalError)
    async def approval_error(_, exc):
        return JSONResponse({"detail": str(exc)}, 409)

    # ---- Who may see and change what ------------------------------------
    # Everyone sees the owner's jobs. A visitor's job is seen by that visitor and the owner only.

    guests = config.settings()["guests"]

    def scope(request: Request) -> tuple[str, tuple]:
        """SQL that limits `jobs j` to what this caller may see."""
        if auth.is_writer(request):
            return "1", ()
        return "(j.guest IS NULL OR j.guest = ?)", (auth.guest_of(request) or "",)

    def need_job(job_id: str, request: Request | None = None) -> dict:
        where, args = scope(request) if request else ("1", ())
        job = db.one(f"SELECT j.* FROM jobs j WHERE j.id = ? AND {where}", job_id, *args)
        if not job:
            raise HTTPException(404, "There is no job with that ID.")
        job.pop("guest")
        return job

    def owns(request: Request, job_id: str) -> str:
        """The owner may change any job, a visitor only their own. Returns how they proved it."""
        if via := auth.is_writer(request):
            return via
        guest = auth.guest_of(request)
        if guest and db.one("SELECT id FROM jobs WHERE id = ? AND guest = ?", job_id, guest):
            return "visitor"
        raise HTTPException(401, "Only the owner of this STAFF can do that.")

    def guest_allowance(guest: str | None) -> dict:
        since = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(timespec="seconds")
        row = db.one("SELECT count(*) AS total, coalesce(sum(guest = ?), 0) AS mine FROM jobs "
                     "WHERE guest IS NOT NULL AND created_at > ?", guest or "", since)
        return {"limit": guests["per_visitor"], "left": max(0, min(guests["per_visitor"] - row["mine"],
                                                                 guests["per_day"] - row["total"])),
                "mine_left": max(0, guests["per_visitor"] - row["mine"])}

    def guest_job(text: str, request: Request, response: Response) -> str:
        if not guests["enabled"] or not config.local().get("password_hash"):
            raise HTTPException(401, "Sign in to make changes.")
        if len(text) > guests["max_length"]:
            raise HTTPException(422, f"Please keep your request under {guests['max_length']} characters.")
        guest = auth.guest_of(request)
        allowance = guest_allowance(guest)
        if not allowance["mine_left"]:
            raise HTTPException(429, f"You have used your {guests['per_visitor']} jobs for today. Come back tomorrow, or look through the finished ones.")
        if not allowance["left"]:
            raise HTTPException(429, "Visitors have used all of today's free jobs. You can still open the finished ones.")
        active = db.all("SELECT guest FROM jobs WHERE guest IS NOT NULL AND state IN ('PENDING', 'RUNNING')")
        if guest and any(row["guest"] == guest for row in active):
            raise HTTPException(429, "Your last job is still running. Wait for it to finish, or cancel it.")
        if len(active) >= guests["at_once"]:
            raise HTTPException(429, "The staff are busy with other visitors. Try again in a minute.")
        if not guest:
            guest, value = auth.new_guest()
            response.set_cookie(auth.GUEST_COOKIE, value, max_age=30 * 86400, httponly=True, samesite="strict", secure=secure(request))
        return staff.create_job(text, "guest", guest=guest)[0]

    def secure(request: Request) -> bool:
        return request.url.hostname not in ("localhost", "127.0.0.1", "testserver")

    def approval_for(request: Request, approval_id: str) -> str:
        row = db.one("SELECT job_id FROM approvals WHERE id = ?", approval_id)
        return owns(request, row["job_id"] if row else "")

    def deliverables(where: str = "1", *args) -> list[dict]:
        rows = db.all(f"SELECT id, job_id, kind, title, filename, mime, summary, created_at FROM deliverables "
                      f"WHERE {where} ORDER BY created_at DESC, rowid LIMIT 100", *args)
        actions = db.all("SELECT job_id, operation, status, result, error, payload FROM actions WHERE operation = 'upload_file'")
        by_file = {a["payload"]["deliverable_id"]: a for a in actions}
        approvals = {a["job_id"]: a["status"] for a in db.all("SELECT job_id, status FROM approvals")}
        for row in rows:
            action = by_file.get(row["id"])
            row["approval"] = approvals.get(row["job_id"])
            row["delivery"] = action and {"status": action["status"], "error": action["error"], **(action["result"] or {})}
        return rows

    # ---- Session --------------------------------------------------------

    @app.get("/api/health")
    async def health():
        return {"ok": True, "role": "coordinator", "mode": registry.mode}

    @app.get("/api/session")
    async def session(request: Request):
        return {"can_edit": bool(auth.is_writer(request)), "mode": registry.mode,
                "needs_password": not config.local().get("password_hash"),
                "guest": guest_allowance(auth.guest_of(request)) if guests["enabled"] and config.local().get("password_hash") else None}

    @app.post("/api/session")
    async def login(body: Login, request: Request, response: Response):
        if not await asyncio.to_thread(auth.check_password, body.password):
            raise HTTPException(401, "That password is not right.")
        response.set_cookie(auth.COOKIE, auth.new_session(), max_age=auth.DAYS * 86400, httponly=True,
                            samesite="strict", secure=secure(request))
        return {"can_edit": True}

    @app.post("/api/session/setup")
    async def first_password(body: Login, request: Request, response: Response):
        """The first visitor chooses the password. The Sprite URL is private at that point, so only
        people who can sign in to the Fly.io organization reach this."""
        if config.local().get("password_hash"):
            raise HTTPException(409, "A password is already set.")
        if len(body.password) < 10:
            raise HTTPException(422, "Use at least 10 characters.")
        auth.set_password(body.password)
        return await login(body, request, response)

    @app.delete("/api/session")
    async def logout(response: Response):
        response.delete_cookie(auth.COOKIE)
        return {"can_edit": False}

    # ---- Jobs -----------------------------------------------------------

    @app.post("/api/jobs", status_code=201)
    async def create_job(body: NewJob, request: Request, response: Response):
        text = body.request.strip()
        return need_job(staff.create_job(text)[0] if auth.is_writer(request) else guest_job(text, request, response))

    @app.get("/api/jobs")
    async def list_jobs(request: Request, limit: int = 50):
        where, args = scope(request)
        return db.all("SELECT id, request, title, state, mode, source, error, created_at, started_at, finished_at "
                      f"FROM jobs j WHERE {where} ORDER BY created_at DESC, rowid DESC LIMIT ?", *args, max(1, min(limit, 200)))

    @app.get("/api/jobs/{job_id}")
    async def job_detail(job_id: str, request: Request):
        job = need_job(job_id, request)
        staff.approvals.expire_old()
        approval = db.one("SELECT id FROM approvals WHERE job_id = ?", job_id)
        return {**need_job(job_id), "result": job["result"],
                "tasks": db.all("SELECT id, step, worker, kind, objective, state, attempts, error, runner, created_at, "
                                "started_at, finished_at FROM tasks WHERE job_id = ? ORDER BY rowid", job_id),
                "events": db.all("SELECT * FROM events WHERE job_id = ? ORDER BY id", job_id),
                "approval": decidable(request, staff.approvals.get(approval["id"])) if approval else None,
                "deliverables": deliverables("job_id = ?", job_id)}

    @app.post("/api/jobs/{job_id}/cancel")
    async def cancel(job_id: str, request: Request):
        need_job(job_id, request)
        owns(request, job_id)
        if not staff.cancel(job_id):
            raise HTTPException(409, "Only a job that is waiting or running can be cancelled.")
        return need_job(job_id)

    @app.post("/api/jobs/{job_id}/retry-delivery")
    async def retry_delivery(job_id: str, _=Depends(auth.writer)):
        if need_job(job_id)["state"] != JobState.APPROVED:
            raise HTTPException(409, "This job has no approved delivery waiting.")
        staff.deliver(job_id)
        return {"ok": True}

    @app.post("/api/daily-brief")
    async def daily_brief(_=Depends(auth.writer)):
        briefing = preferences.load(db)["briefing"]
        date = datetime.now(ZoneInfo(briefing["timezone"])).date().isoformat()
        job_id, created = staff.create_job(briefing["request"], "schedule", f"daily:{date}")
        return {"job_id": job_id, "created": created}

    def decidable(request: Request, approval: dict) -> dict:
        """Marks whether this caller may decide it, so the page only offers buttons that work."""
        try:
            return {**approval, "can_decide": bool(owns(request, approval["job_id"]))}
        except HTTPException:
            return {**approval, "can_decide": False}

    # ---- Agents ---------------------------------------------------------

    def agent(agent_id: str, request: Request) -> dict:
        where, args = scope(request)
        info = config.agents().get(agent_id)
        if not info:
            raise HTTPException(404, "There is no agent with that ID.")
        current = db.one("SELECT t.id, t.kind, t.objective, t.job_id, t.started_at, j.title FROM tasks t "
                         f"JOIN jobs j ON j.id = t.job_id WHERE t.worker = ? AND t.state = 'RUNNING' AND {where} "
                         "ORDER BY t.started_at DESC", agent_id, *args)
        if agent_id == "coordinator" and not current:
            current = db.one("SELECT id AS job_id, title, 'coordinating' AS kind, request AS objective, started_at "
                             f"FROM jobs j WHERE state = 'RUNNING' AND {where} LIMIT 1", *args)
        last = db.one("SELECT max(coalesce(finished_at, started_at)) AS at FROM tasks WHERE worker = ?", agent_id)["at"]
        counts = db.one("SELECT sum(state = 'COMPLETED') AS done, sum(state = 'FAILED') AS failed FROM tasks "
                        "WHERE worker = ?", agent_id)
        desk = info.get("desk", agent_id)  # The Presenter shares the Coordinator's Sprite.
        seen = db.get_kv(f"seen:{desk}")
        ready = desk == "coordinator" or desk in dispatcher.peers
        idle = "idle"
        if agent_id == "presenter":
            ready = any(c["name"] == "deepgram" and c["status"] == "connected" for c in (seen or {}).get("connectors", []))
            idle = "off" if preferences.load(db)["audio"] == "off" else "idle"
        return {"id": agent_id, "name": info["name"], "role": info["role"],
                "status": "working" if current else idle if ready else "not_set_up",
                "current_task": current, "last_active": last, "completed": counts["done"] or 0,
                "failed": counts["failed"] or 0, "last_check": seen,
                "runner": (db.one("SELECT runner FROM tasks WHERE worker = ? AND runner IS NOT NULL "
                                  "ORDER BY rowid DESC LIMIT 1", agent_id) or seen or {}).get("runner")}

    @app.get("/api/agents")
    async def agents(request: Request):
        return [agent(a, request) for a in config.agents()]

    @app.get("/api/agents/{agent_id}")
    async def agent_detail(agent_id: str, request: Request):
        where, args = scope(request)
        return {**agent(agent_id, request), "tasks": db.all(
            "SELECT t.id, t.job_id, t.kind, t.objective, t.state, t.attempts, t.error, t.runner, t.started_at, "
            f"t.finished_at, j.title FROM tasks t JOIN jobs j ON j.id = t.job_id WHERE t.worker = ? AND {where} "
            "ORDER BY t.rowid DESC LIMIT 40", agent_id, *args)}

    async def check(agent_id: str) -> dict:
        """Ask the agent's own Sprite. This wakes it if it is asleep."""
        try:
            if agent_id == "coordinator":
                result = {"runner": await sprite.identity(), "connectors": await registry.health()}
            else:
                result = await dispatcher.health(agent_id)
            seen = {"at": now(), "reachable": True, "runner": result["runner"], "connectors": result["connectors"]}
        except (httpx.HTTPError, StepFailed) as exc:
            seen = {"at": now(), "reachable": False, "error": str(exc) or type(exc).__name__, "connectors": []}
        db.set_kv(f"seen:{agent_id}", seen)
        return seen

    @app.post("/api/agents/{agent_id}/check")
    async def check_agent(agent_id: str, request: Request, _=Depends(auth.writer)):
        agent(agent_id, request)
        await check(config.agents()[agent_id].get("desk", agent_id))
        return agent(agent_id, request)

    # ---- Approvals ------------------------------------------------------

    @app.get("/api/approvals")
    async def approvals(request: Request, status: str | None = ApprovalState.PENDING_APPROVAL):
        # Visitors' practice approvals stay out of the owner's list; the owner can open them from Jobs.
        where, args = ("j.guest IS NULL", ()) if auth.is_writer(request) else scope(request)
        return [decidable(request, a) for a in staff.approvals.list(None if status == "all" else status, where, args)]

    @app.post("/api/approvals/{approval_id}/approve")
    async def approve(approval_id: str, request: Request):
        via = approval_for(request, approval_id)
        staff.deliver(staff.approvals.approve(approval_id, via))
        return staff.approvals.get(approval_id)

    @app.post("/api/approvals/{approval_id}/reject")
    async def reject(approval_id: str, request: Request, body: Rejection | None = None):
        via = approval_for(request, approval_id)
        staff.approvals.reject(approval_id, body.reason if body else None, via)
        return staff.approvals.get(approval_id)

    # ---- Deliverables, connectors, settings -----------------------------

    @app.get("/api/deliverables")
    async def list_deliverables(request: Request):
        where, args = ("j.guest IS NULL", ()) if auth.is_writer(request) else scope(request)
        return deliverables(f"job_id IN (SELECT j.id FROM jobs j WHERE {where})", *args)

    @app.get("/api/deliverables/{deliverable_id}")
    async def download(deliverable_id: str, request: Request):
        where, args = scope(request)
        row = db.one(f"SELECT d.* FROM deliverables d JOIN jobs j ON j.id = d.job_id WHERE d.id = ? AND {where}", deliverable_id, *args)
        if not row:
            raise HTTPException(404, "There is no file with that ID.")
        content = bytes.fromhex(row["content"]) if row["mime"].startswith("audio/") else row["content"]
        headers = {"Content-Disposition": f'attachment; filename="{row["filename"]}"'}
        if isinstance(content, bytes):  # Players, Safari above all, ask for audio in pieces.
            headers["Accept-Ranges"] = "bytes"
            asked = re.fullmatch(r"bytes=(\d+)-(\d*)", request.headers.get("range", ""))
            if asked and int(asked[1]) < len(content):
                first, last = int(asked[1]), min(int(asked[2] or len(content)), len(content) - 1)
                headers["Content-Range"] = f"bytes {first}-{last}/{len(content)}"
                return Response(content[first:last + 1], 206, headers, row["mime"])
        return Response(content, media_type=row["mime"], headers=headers)

    def connector_list() -> dict:
        merged, checked = {}, None
        for agent_id in config.agents():
            seen = db.get_kv(f"seen:{agent_id}")
            if not seen:
                continue
            checked = max(filter(None, [checked, seen["at"]]))
            for item in seen["connectors"]:
                entry = merged.setdefault(item["name"], {**item, "agents": []})
                entry["agents"].append({"agent": agent_id, "status": item["status"], "detail": item["detail"]})
                if item["status"] != "connected":  # Show the worst state any agent sees.
                    entry.update(status=item["status"], detail=item["detail"])
        items = []
        for spec in config.load_yaml("connectors")["connectors"]:
            items.append(merged.get(spec["name"], {
                "name": spec["name"], "label": spec["label"], "capability": spec["capability"],
                "optional": spec.get("optional", False), "status": "unchecked", "detail": "Not checked yet", "agents": []}))
        return {"checked_at": checked, "mode": registry.mode, "connectors": items}

    @app.get("/api/connectors")
    async def connectors():
        return connector_list()

    @app.post("/api/connectors/check")
    async def check_connectors(_=Depends(auth.writer)):
        await asyncio.gather(*(check(a) for a, info in config.agents().items() if "desk" not in info))
        return connector_list()

    @app.get("/api/settings")
    async def get_settings():
        return {**preferences.load(db), "schedule": await scheduler.status()}

    @app.put("/api/settings")
    async def put_settings(body: preferences.Preferences, _=Depends(auth.writer)):
        before = preferences.load(db)
        saved = preferences.save(db, body)
        try:
            schedule = await (scheduler.apply(saved["briefing"]) if saved["briefing"] != before["briefing"]
                              else scheduler.status())
        except (RuntimeError, TimeoutError) as exc:
            preferences.save(db, preferences.Preferences(**{**saved, "briefing": before["briefing"]}))
            raise HTTPException(502, f"Your writing settings were saved, but Fly.io did not accept the new schedule: {exc}")
        return {**saved, "schedule": schedule}

    @app.get("/api/activity")
    async def activity(request: Request, limit: int = 30):
        where, args = ("j.guest IS NULL", ()) if auth.is_writer(request) else scope(request)
        return db.all(f"SELECT e.*, j.title FROM events e LEFT JOIN jobs j ON j.id = e.job_id WHERE {where} "
                      "ORDER BY e.id DESC LIMIT ?", *args, max(1, min(limit, 100)))

    site = config.ROOT / "frontend" / "out"
    if site.exists():
        app.mount("/", StaticFiles(directory=site, html=True))
    return app
