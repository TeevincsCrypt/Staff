"""Human approval. The only code path that performs an external write starts in `approve`."""
import hashlib
import json
from datetime import datetime, timedelta, timezone

from .. import config, log
from ..connectors.base import ProposedAction
from ..connectors.gateway import ConnectorError
from ..db import Database, new_id, now
from ..models import ActionState, ApprovalState, JobState


class ApprovalError(Exception):
    pass


def done(summary: str) -> str:
    """The proposal's wording, once it has happened."""
    return summary.replace("Save ", "Saved ", 1).replace("Remember ", "Remembered ", 1)


def fingerprint(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


class Approvals:
    def __init__(self, db: Database, registry):
        self.db, self.registry = db, registry
        # An action caught mid-flight by a restart is retried only by a person. Adapters are idempotent.
        with db.tx() as c:
            c.execute("UPDATE actions SET status = 'FAILED', error = 'Interrupted by a restart. Safe to retry.' "
                      "WHERE status = 'EXECUTING'")

    def request(self, job_id: str, summary: str, actions: list[ProposedAction]) -> str:
        approval_id = new_id("apr")
        expires = datetime.now(timezone.utc) + timedelta(hours=config.settings()["approvals"]["expire_hours"])
        self.db.insert("approvals", id=approval_id, job_id=job_id, summary=summary,
                       status=ApprovalState.PENDING_APPROVAL, created_at=now(),
                       expires_at=expires.isoformat(timespec="seconds"))
        for a in actions:
            self.db.insert("actions", id=new_id("act"), approval_id=approval_id, job_id=job_id, connector=a.connector,
                           operation=a.operation, target=a.target, summary=a.summary, payload=a.payload,
                           payload_sha=fingerprint(a.payload), status=ActionState.PENDING)
        self.db.event("approval_requested", f"Approval requested for {len(actions)} actions", job_id,
                      data={"approval_id": approval_id})
        return approval_id

    def expire_old(self) -> None:
        for row in self.db.all("SELECT id, job_id FROM approvals WHERE status = ? AND expires_at < ?",
                               ApprovalState.PENDING_APPROVAL, now()):
            if self.db.update("approvals", row["id"], "status = ?", (ApprovalState.PENDING_APPROVAL,),
                              status=ApprovalState.EXPIRED, decided_at=now()):
                self._close(row, "expired", "Approval expired without a decision. Nothing was sent.")

    def get(self, approval_id: str) -> dict:
        self.expire_old()
        row = self.db.one("SELECT * FROM approvals WHERE id = ?", approval_id)
        if not row:
            raise ApprovalError("There is no approval with that ID.")
        row["actions"] = self.db.all("SELECT * FROM actions WHERE approval_id = ? ORDER BY rowid", approval_id)
        for action in row["actions"]:
            if action["payload"].get("encoding") == "hex":  # Audio is played from its file, not sent inside this record.
                action["payload"].pop("content")
        return row

    def list(self, status: str | None = ApprovalState.PENDING_APPROVAL, where: str = "1", args: tuple = ()) -> list[dict]:
        """`where` limits the list to jobs (as `j`) that the caller may see."""
        self.expire_old()
        rows = self.db.all(f"SELECT a.id FROM approvals a JOIN jobs j ON j.id = a.job_id WHERE (? IS NULL OR a.status = ?) "
                           f"AND {where} ORDER BY a.created_at DESC LIMIT 50", status, status, *args)
        return [self.get(r["id"]) for r in rows]

    def _decide(self, approval_id: str, status: ApprovalState, via: str, reason: str | None = None) -> dict:
        row = self.get(approval_id)
        # The WHERE clause makes the decision atomic: two clicks cannot both succeed.
        if not self.db.update("approvals", approval_id, "status = ?", (ApprovalState.PENDING_APPROVAL,),
                              status=status, decided_at=now(), decided_via=via, reason=reason):
            raise ApprovalError(f"This request is already {self.get(approval_id)['status'].lower()}.")
        log.info("approval_decided", approval_id=approval_id, job=row["job_id"], status=status, via=via)
        return row

    def _close(self, row: dict, kind: str, message: str) -> None:
        with self.db.tx() as c:
            c.execute("UPDATE actions SET status = ? WHERE approval_id = ?", (ActionState.CANCELLED, row["id"]))
        self.db.update("jobs", row["job_id"], state=JobState.CANCELLED, finished_at=now(), error=message)
        self.db.event(kind, message, row["job_id"], agent="you" if kind == "rejected" else "coordinator")

    def reject(self, approval_id: str, reason: str | None, via: str) -> None:
        row = self._decide(approval_id, ApprovalState.REJECTED, via, reason)
        self._close(row, "rejected", "You rejected this delivery. Nothing was sent." + (f" Reason: {reason}" if reason else ""))

    def approve(self, approval_id: str, via: str) -> str:
        """Record the decision. The caller then runs `execute`."""
        row = self._decide(approval_id, ApprovalState.APPROVED, via)
        self.db.update("jobs", row["job_id"], state=JobState.APPROVED)
        self.db.event("approved", "You approved the delivery", row["job_id"], agent="you")
        return row["job_id"]

    async def execute(self, job_id: str) -> None:
        """Run approved actions that have not succeeded yet. Each runs at most once at a time."""
        rows = self.db.all("SELECT a.* FROM actions a JOIN approvals p ON p.id = a.approval_id "
                           "WHERE a.job_id = ? AND p.status = ? ORDER BY a.rowid", job_id, ApprovalState.APPROVED)
        # A visitor may practise approving, but nothing a visitor approves ever reaches a connector.
        practice = bool(self.db.one("SELECT 1 AS yes FROM jobs WHERE id = ? AND guest IS NOT NULL", job_id))
        for action in rows:
            if not self.db.update("actions", action["id"], "status IN (?, ?)", (ActionState.PENDING, ActionState.FAILED),
                                  status=ActionState.EXECUTING, attempts=action["attempts"] + 1, error=None):
                continue
            label = self.registry.connectors[action["connector"]].label if action["connector"] in self.registry.connectors \
                else action["connector"]
            try:
                if fingerprint(action["payload"]) != action["payload_sha"]:
                    raise ConnectorError("rejected", "The content changed after approval, so it was not sent.")
                result = {"simulated": True} if practice else await self.registry.get(action["connector"]).execute(action)
            except Exception as exc:
                message = str(exc) if isinstance(exc, ConnectorError) else f"Unexpected {type(exc).__name__}"
                log.error("action_failed", exc_info=not isinstance(exc, ConnectorError), action=action["id"], error=message)
                self.db.update("actions", action["id"], status=ActionState.FAILED, error=message)
                self.db.event("delivery_failed", f"{label}: {message}", job_id)
            else:
                self.db.update("actions", action["id"], status=ActionState.DONE, result=result, executed_at=now())
                self.db.event("delivered", f"{done(action['summary'])} ({label}{', simulated' if result.get('simulated') else ''})",
                              job_id, data=result)
        left = self.db.one("SELECT count(*) AS n FROM actions WHERE job_id = ? AND status NOT IN (?, ?)",
                           job_id, ActionState.DONE, ActionState.CANCELLED)["n"]
        if rows and not left and self.db.update("jobs", job_id, "state = ?", (JobState.APPROVED,),
                                                state=JobState.COMPLETED, finished_at=now(), error=None):
            self.db.event("completed", "Job completed", job_id)
        elif left:
            self.db.update("jobs", job_id, error=f"{left} approved actions are still waiting to be delivered.")
