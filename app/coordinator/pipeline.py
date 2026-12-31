"""The core workflow: plan → recall → research → draft → fact-check → validate → approval."""
import asyncio
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from .. import config, grounding, log, sprite
from ..approvals.service import Approvals
from ..connectors.base import Package
from ..connectors.gateway import ConnectorError
from ..db import Database, new_id, now
from ..log import job_id_var
from ..models import JobState, Plan, TaskState
from . import preferences, report
from .dispatch import Dispatcher, StepFailed


MAX_ROUNDS = 3
def tidy(steps: str) -> str:
    text = re.sub(r"(\d) x (\w+)", lambda m: f"{m[1]} {m[2].replace('_', ' ')}{'s' if m[1] != '1' else ''}", steps)
    return re.sub(r"\bx (post|thread)", r"X \1", text)


def count_of(items: list, noun: str) -> str:
    return f"{len(items)} {noun}{'' if len(items) == 1 else 's'}"


COUNTS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
X_POSTS = re.compile(r"\b(a|an|one|two|three|four|five|[1-5])\s+(?:[\w-]+\s+){0,4}?(?:x|twitter)[\s/]+(?:twitter\s+)?posts?\b|"
                     r"\b(a|one|two|three|four|five|[1-5])\s+(?:[\w-]+\s+){0,3}?tweets?\b", re.I)


def exact_counts(plan: dict, request: str) -> dict:
    """When the user names a number of X posts, that number wins over the model's reading of it."""
    if match := X_POSTS.search(request):
        word = (match[1] or match[2]).lower()
        others = [c for c in plan["content"] if c["format"] not in ("x_post", "general")]
        notes = " ".join(c["notes"] for c in plan["content"] if c["format"] == "x_post")
        plan["content"] = [{"format": "x_post", "count": COUNTS.get(word) or int(word), "notes": notes}, *others]
    return plan


def small(plan: dict) -> dict:
    """A visitor's job: at most five findings and three pieces of writing."""
    left, content = 3, []
    for item in plan["content"]:
        if count := min(item["count"], left):
            content.append({**item, "count": count})
            left -= count
    return {**plan, "finding_count": min(plan["finding_count"], 5), "content": content}


class Coordinator:
    def __init__(self, db: Database, registry, dispatcher: Dispatcher):
        self.db, self.registry, self.dispatch = db, registry, dispatcher
        self.approvals = Approvals(db, registry)
        self.lock = asyncio.Lock()  # One job at a time keeps within free model limits.
        self.running: dict[str, asyncio.Task] = {}

    # ---- Job lifecycle ------------------------------------------------------

    def create_job(self, request: str, source: str = "user", dedupe_key: str | None = None,
                   guest: str | None = None) -> tuple[str, bool]:
        """Returns (job ID, whether it is new). A repeated dedupe key returns the existing job."""
        if dedupe_key and (row := self.db.one("SELECT id FROM jobs WHERE dedupe_key = ?", dedupe_key)):
            return row["id"], False
        job_id = new_id("job")
        self.db.insert("jobs", id=job_id, request=request, state=JobState.PENDING, mode=self.registry.mode,
                       source=source, dedupe_key=dedupe_key, guest=guest, created_at=now())
        self.db.event("received", "Scheduled briefing started" if source == "schedule" else "Request received",
                      job_id, agent="schedule" if source == "schedule" else "you")
        self.start(job_id)
        return job_id, True

    def _spawn(self, key: str, work) -> None:
        task = asyncio.create_task(work)
        self.running[key] = task
        task.add_done_callback(lambda _: self.running.pop(key, None))

    def start(self, job_id: str) -> None:
        self._spawn(job_id, self._run(job_id))

    def resume(self) -> None:
        """Pick up jobs that a restart interrupted. Finished steps are not repeated."""
        for row in self.db.all("SELECT id FROM jobs WHERE state IN (?, ?) ORDER BY created_at",
                               JobState.PENDING, JobState.RUNNING):
            self.db.event("resumed", "Coordinator resumed this job after a restart", row["id"])
            self.start(row["id"])

    def cancel(self, job_id: str) -> bool:
        if not self.db.update("jobs", job_id, "state IN (?, ?)", (JobState.PENDING, JobState.RUNNING),
                              state=JobState.CANCELLED, finished_at=now()):
            return False
        if task := self.running.get(job_id):
            task.cancel()
        self.db.event("cancelled", "You cancelled this job", job_id, agent="you")
        return True

    def deliver(self, job_id: str) -> None:
        async def work():
            job_id_var.set(job_id)
            async with sprite.keep_awake():
                await self.approvals.execute(job_id)
        self._spawn(f"{job_id}:deliver", work())

    async def _run(self, job_id: str) -> None:
        job_id_var.set(job_id)
        try:
            async with sprite.keep_awake(), self.lock:
                if self.db.update("jobs", job_id, "state IN (?, ?)", (JobState.PENDING, JobState.RUNNING),
                                  state=JobState.RUNNING, started_at=now()):
                    await self._work(self.db.one("SELECT * FROM jobs WHERE id = ?", job_id))
        except (StepFailed, ConnectorError) as exc:
            self._fail(job_id, str(exc))
        except Exception as exc:
            log.error("job_crashed", exc_info=True)
            self._fail(job_id, f"Unexpected {type(exc).__name__} in the Coordinator. See the logs.")

    def _fail(self, job_id: str, message: str) -> None:
        with self.db.tx() as c:
            c.execute("UPDATE tasks SET state = ?, error = coalesce(error, ?), finished_at = ? WHERE job_id = ? AND state = ?",
                      (TaskState.FAILED, message, now(), job_id, TaskState.RUNNING))
        self.db.update("jobs", job_id, state=JobState.FAILED, error=message, finished_at=now())
        self.db.event("failed", f"Job failed: {message}", job_id)
        log.error("job_failed", error=message)

    async def _own(self, job_id: str, kind: str, objective: str, work) -> dict:
        """A step the Coordinator does itself, recorded like any other task."""
        task = self.dispatch.begin(job_id, kind, "coordinator", kind, objective)
        if task["state"] == TaskState.COMPLETED:
            return task["result"]
        self.db.update("tasks", task["id"], state=TaskState.RUNNING, attempts=task["attempts"] + 1, started_at=now(),
                       runner=await sprite.identity())
        result = await work()
        self.db.update("tasks", task["id"], state=TaskState.COMPLETED, result=result, finished_at=now())
        return result

    # ---- The work -----------------------------------------------------------

    async def _work(self, job: dict) -> None:
        job_id, request = job["id"], job["request"]
        prefs = preferences.load(self.db)
        today = datetime.now(ZoneInfo(prefs["briefing"]["timezone"])).strftime("%A, %Y-%m-%d")

        async def make_plan():
            plan, model = await self.registry.capability("llm").complete(
                config.prompt("coordinator.md"), f"Today is {today}. Plan this request:\n{request}",
                Plan, tier="fast", max_tokens=900)
            plan = exact_counts(plan.model_dump(), request)
            return {**(small(plan) if job["guest"] else plan), "model": model}

        plan = await self._own(job_id, "plan", "Break the request into assignments", make_plan)
        self.db.update("jobs", job_id, title=plan["title"])
        steps = (["research"] if plan["needs_research"] else []) + [f"{c['count']} x {c['format']}" for c in plan["content"]]
        if not steps:
            raise StepFailed("The request did not ask for research or content.")
        self.db.event("planned", f"Coordinator planned: {tidy(', '.join(steps))}", job_id)

        topic = plan["research_topic"] or plan["objective"]
        recalled = await self._own(job_id, "recall", "Look up related memories", lambda: self._recall(job, topic))

        research = None
        if plan["needs_research"]:
            research = await self.dispatch.run(job_id, "research", "researcher", "research", plan["objective"], {
                "topic": topic, "today": today, "recency": plan["recency"], "finding_count": plan["finding_count"],
                "opportunity_count": plan["opportunity_count"], "memory": recalled["research"]})
        findings = research["findings"] if research else []

        drafts = []
        if plan["content"]:
            drafts = await self._write(job, plan, research, recalled["writing"], prefs, today)

        await self._package(job, plan, research, findings, drafts, prefs)

    async def _recall(self, job: dict, topic: str) -> dict:
        job_id = job["id"]
        if job["guest"]:
            self.db.event("memory_skipped", "Memory is the owner's, so it is not used for a visitor's job", job_id)
            return {"available": False, "research": [], "writing": []}
        try:
            memory = self.registry.capability("memory")
            found = {"research": await memory.search(topic, "research", 4),
                     "writing": await memory.search(topic, "writing", 3)}
        except ConnectorError as exc:
            self.db.event("memory_unavailable", f"Memory unavailable, continuing without it: {exc}", job_id)
            return {"available": False, "research": [], "writing": []}
        count = len(found["research"]) + len(found["writing"])
        self.db.event("recalled", f"Coordinator recalled {count} related memories", job_id)
        return {"available": True, **found}

    async def _write(self, job: dict, plan: dict, research: dict | None, examples: list, prefs: dict, today: str) -> list[dict]:
        job_id, findings = job["id"], research["findings"] if research else []
        profile = preferences.active_profile(prefs)
        base = {"request": job["request"], "today": today, "findings": findings,
                "opportunities": research["opportunities"] if research else [], "examples": examples, "profile": profile}
        context = "" if research else job["request"]
        slots = [{"format": c["format"], "count": 1, "notes": c["notes"]} for c in plan["content"] for _ in range(c["count"])]
        drafts: list[dict | None] = [None] * len(slots)

        def needs_work(draft: dict | None) -> bool:
            return draft is None or bool(draft["blocking"] or draft["flags"])

        # Only drafts with a problem are rewritten; good ones are kept as they are.
        for round_ in range(1, MAX_ROUNDS + 1):
            todo = [i for i, d in enumerate(drafts) if (needs_work(d) if round_ <= 2 else d is None or d["blocking"])]
            if not todo:
                break
            extra, suffix = {}, "" if round_ == 1 else f"-{round_}"
            if round_ > 1:
                notes = [f"Draft {n}: {p}" for n, i in enumerate(todo, 1)
                         for p in (drafts[i]["blocking"] + drafts[i]["flags"] if drafts[i] else ["It was missing."])]
                self.db.event("revision", f"Coordinator sent {len(todo)} of {len(drafts)} drafts back for changes", job_id, data=notes)
                extra = {"previous": [{"text": drafts[i]["text"] if drafts[i] else "(missing)"} for i in todo],
                         "feedback": "\n".join(notes), "kept": [d["text"] for i, d in enumerate(drafts) if d and i not in todo]}
            try:
                written = (await self.dispatch.run(job_id, f"draft{suffix}", "editor", "draft", plan["objective"], {
                    **base, "content": [slots[i] for i in todo], **extra}))["drafts"][:len(todo)]
                for i, draft in zip(todo, written):
                    draft["format"] = slots[i]["format"]
                checked = await self.dispatch.run(
                    job_id, f"factcheck{suffix}", "researcher", "factcheck", "Check the drafts against the research",
                    {"drafts": written, "findings": findings, "context": f"{context} {today}"})
            except StepFailed as exc:
                if round_ == 1:
                    raise
                self.db.event("revision_failed", f"Revision failed, using the earlier drafts: {exc}", job_id)
                break
            for i, draft, check in zip(todo, written, checked["checks"]):
                self._judge(draft, check, findings, profile, checked["model_checked"])
                others = [d for j, d in enumerate(drafts) if d and j != i and slots[j]["format"] == slots[i]["format"]]
                if len(findings) > len(slots) and any(set(d["finding_ids"]) == set(draft["finding_ids"]) for d in others):
                    used = sorted({f for d in others for f in d["finding_ids"]})
                    draft["blocking"].append(f"Covers the same story as another draft. Use a finding other than {', '.join(used)}")
                old = drafts[i]
                # Never replace a usable draft with one that cannot be used.
                if old is None or old["blocking"] or not draft["blocking"]:
                    drafts[i] = draft

        for d in drafts:
            if d and d["blocking"]:
                self.db.event("draft_removed", f"Removed a draft: {'; '.join(d['blocking'])}", job_id)
        kept = [d for d in drafts if d and not d["blocking"]]
        if not kept:
            raise StepFailed("No draft passed the checks against the research.")
        return kept

    @staticmethod
    def _judge(draft: dict, check: dict, findings: list, profile: dict, model_checked: bool) -> None:
        """`blocking` problems remove a draft. `flags` are shown to the person who approves it."""
        draft["blocking"] = [f"Figure not in the research: {n}" for n in check["unsupported_figures"]]
        draft["blocking"] += [f"Cites unknown finding {x}" for x in check["unknown_findings"]]
        if findings and not draft["finding_ids"]:
            draft["blocking"].append("Cites no research finding")
        problems = grounding.format_problems(draft, profile.get("avoid", []))
        draft["blocking"] += [p for p in problems if not p.startswith("Uses phrases")]
        draft["flags"] = [p for p in problems if p.startswith("Uses phrases")]
        draft["flags"] += [f"Possibly unsupported: {c}" for c in check["doubtful_claims"]]
        if not model_checked:
            draft["flags"].append("Only figures were checked; the fact-check model was unavailable.")

    async def _package(self, job, plan, research, findings, drafts, prefs) -> None:
        job_id, title, mode = job["id"], plan["title"], self.registry.mode
        zone = prefs["briefing"]["timezone"]
        files = []
        if research:
            files.append(report.deliverable(
                job_id, "report", title, report.filename(title, "report", job_id, zone),
                report.research_report(title, job["request"], research, mode), research["executive_summary"]))
        if drafts:
            files.append(report.deliverable(
                job_id, "content", f"{title}: drafts", report.filename(title, "drafts", job_id, zone),
                report.content_file(title, drafts, findings, mode), f"{len(drafts)} drafts ready for review"))
        wanted = prefs["audio"] == "all" or (prefs["audio"] == "briefing" and job["source"] == "schedule")
        wanted = wanted and not job["guest"]  # Speech is the one paid service.
        if wanted and research and (audio := await self._audio(job_id, title, research, zone)):
            files.append(audio)
        for file in files:
            self.db.insert("deliverables", **{k: v for k, v in file.items() if k != "encoding"})
        shown = [{k: v for k, v in d.items() if k != "blocking"} for d in drafts]
        self.db.event("validated", f"Coordinator validated {count_of(findings, 'finding')} and {count_of(drafts, 'draft')}", job_id)

        actions = self.registry.propose(Package(job_id, title, job["source"], now(), files, findings, shown))
        self.db.update("jobs", job_id, state=JobState.AWAITING_APPROVAL if actions else JobState.COMPLETED,
                       result={"research": research, "drafts": shown}, finished_at=None if actions else now())
        if actions:
            self.approvals.request(job_id, f"Deliver “{title}”", actions)

    async def _audio(self, job_id: str, title: str, research: dict, zone: str) -> dict | None:
        """The Presenter's step. It is recorded like any task, but a failure never stops the job."""
        task = self.dispatch.begin(job_id, "speech", "presenter", "speech", "Read the report aloud")
        self.db.update("tasks", task["id"], state=TaskState.RUNNING, attempts=task["attempts"] + 1, started_at=now(),
                       error=None, runner=await sprite.identity())
        try:
            audio = await self.registry.capability("speech").speak(report.spoken(title, research))
        except ConnectorError as exc:
            self.db.update("tasks", task["id"], state=TaskState.FAILED, error=str(exc), finished_at=now())
            self.db.event("audio_unavailable", f"Audio skipped: {exc}", job_id, agent="presenter")
            return None
        self.db.update("tasks", task["id"], state=TaskState.COMPLETED, finished_at=now())
        self.db.event("audio_ready", "Presenter read the report aloud", job_id, agent="presenter")
        return {**report.deliverable(job_id, "audio", f"{title}: audio", report.filename(title, "audio", job_id, zone, "mp3"),
                                     audio.hex(), "Spoken briefing", "audio/mpeg"), "encoding": "hex"}
