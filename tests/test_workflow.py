import asyncio

import httpx
import pytest

from app import config, scheduler
from app.connectors.deepgram import split
from app.connectors.registry import Registry
from app.coordinator.pipeline import Coordinator, exact_counts, tidy
from app.models import TaskRequest

from conftest import Office


def run(work):
    return asyncio.run(work)


def test_request_to_delivery(office, fake):
    async def go():
        job = await office.job()
        assert job["state"] == "AWAITING_APPROVAL", job["error"]
        assert [(t["step"], t["worker"], t["state"]) for t in job["tasks"]] == [
            ("plan", "coordinator", "COMPLETED"), ("recall", "coordinator", "COMPLETED"),
            ("research", "researcher", "COMPLETED"), ("draft", "editor", "COMPLETED"),
            ("factcheck", "researcher", "COMPLETED")]
        assert all(t["id"] and t["started_at"] and t["finished_at"] for t in job["tasks"])
        # Nothing left the building before approval.
        assert not fake.files and not fake.vectors and not fake.folders
        kinds = [(a["connector"], a["operation"]) for a in job["approval"]["actions"]]
        assert kinds == [("pinecone", "upsert_memory"), ("box", "upload_file"), ("box", "upload_file")]

        answer = await office.api.post(f"/api/approvals/{job['approval']['id']}/approve")
        assert answer.status_code == 200
        await office.settle()
        done = (await office.api.get(f"/api/jobs/{job['id']}")).json()
        assert done["state"] == "COMPLETED"
        assert len(fake.files) == 2 and len(fake.vectors) == 5
        assert all(d["delivery"]["url"].startswith("https://app.box.com/file/") for d in done["deliverables"])
        assert "https://news.test/client" in (await office.api.get(f"/api/deliverables/{done['deliverables'][0]['id']}")).text \
            + (await office.api.get(f"/api/deliverables/{done['deliverables'][1]['id']}")).text
        # Approving again changes nothing.
        assert (await office.api.post(f"/api/approvals/{job['approval']['id']}/approve")).status_code == 409
        office.staff.deliver(job["id"])
        await office.settle()
        assert fake.count("POST /box/id/upload") == 2 and fake.count("vectors/upsert") == 2
    run(go())


def test_research_is_structured_and_sourced(office):
    async def go():
        r = (await office.job())["result"]["research"]
        for key in ("objective", "executive_summary", "findings", "opportunities", "unresolved_questions", "content_angles"):
            assert key in r
        for f in r["findings"]:
            assert f["verified"] and f["evidence"] and f["sources"][0]["url"].startswith("https://news.test/")
            assert f["sources"][0]["published"] and 0 <= f["confidence"] <= 1
    run(go())


def test_invented_sources_quotes_and_figures(office, fake):
    good = "The Firedancer team released version 1.2 on 25 December"
    fake.scripts["RawResearch"] = [{"executive_summary": "x", "findings": [
        {"title": "Real", "summary": good, "source_ids": ["S1"], "quote": good, "confidence": 0.9},
        {"title": "No source", "summary": "Trust me.", "source_ids": ["S99"], "quote": good},
        {"title": "Fake figure", "summary": "It has 9,000 validators.", "source_ids": ["S1"], "quote": good},
        {"title": "Fake quote", "summary": "A team shipped a client.", "source_ids": ["S1"], "quote": "Nobody ever said these words", "confidence": 0.95}]}]
    fake.posts = [{"format": "x_post", "text": "The Firedancer team shipped a release.", "finding_ids": ["F1"]}] * 2

    async def go():
        findings = (await office.job())["result"]["research"]["findings"]
        assert [f["title"] for f in findings] == ["Real", "Fake quote"]
        assert findings[1]["verified"] is False and findings[1]["confidence"] <= 0.4 and findings[1]["evidence"] == ""
    run(go())


def test_unsupported_draft_is_revised_then_removed(office, fake):
    good = {"format": "x_post", "text": "212 validators now run it.", "finding_ids": ["F1"]}
    bad = {"format": "x_post", "text": "It already has 5,000 validators.", "finding_ids": ["F1"]}
    fake.scripts["Drafts"] = [{"drafts": [good, bad]}, {"drafts": [bad]}, {"drafts": [bad]}]

    async def go():
        job = await office.job()
        assert [d["text"] for d in job["result"]["drafts"]] == [good["text"]]
        kinds = [e["kind"] for e in job["events"]]
        assert "revision" in kinds and "draft_removed" in kinds
        assert [t["step"] for t in job["tasks"]][-2:] == ["draft-3", "factcheck-3"]
    run(go())


def test_doubtful_claims_are_flagged_for_the_human(office, fake):
    doubt = {"checks": [{"draft_number": 1, "unsupported_claims": ["Says it is the first"]}]}
    fake.scripts["CheckResult"] = [doubt, doubt]

    async def go():
        job = await office.job()
        assert job["result"]["drafts"][0]["flags"] == ["Possibly unsupported: Says it is the first"]
        # A doubtful draft is not saved as an example of approved writing.
        assert len(job["approval"]["actions"][0]["payload"]["writing"]) == 1
    run(go())


def test_rejection_sends_nothing(office, fake):
    async def go():
        job = await office.job()
        url = f"/api/approvals/{job['approval']['id']}"
        assert (await office.api.post(url + "/reject", json={"reason": "Too dry"})).json()["status"] == "REJECTED"
        assert (await office.api.post(url + "/approve")).status_code == 409
        office.staff.deliver(job["id"])
        await office.settle()
        assert not fake.files and not fake.vectors
        after = (await office.api.get(f"/api/jobs/{job['id']}")).json()
        assert after["state"] == "CANCELLED" and after["deliverables"]
    run(go())


def test_expired_approval_cannot_be_used(office, fake):
    async def go():
        job = await office.job()
        office.db.update("approvals", job["approval"]["id"], expires_at="2020-01-01T00:00:00+00:00")
        assert (await office.api.post(f"/api/approvals/{job['approval']['id']}/approve")).status_code == 409
        assert (await office.api.get(f"/api/jobs/{job['id']}")).json()["approval"]["status"] == "EXPIRED"
        assert not fake.files
    run(go())


def test_simultaneous_approvals_run_once(office, fake):
    async def go():
        job = await office.job()
        url = f"/api/approvals/{job['approval']['id']}/approve"
        codes = [r.status_code for r in await asyncio.gather(*(office.api.post(url) for _ in range(5)))]
        await office.settle()
        assert sorted(codes) == [200, 409, 409, 409, 409] and fake.count("/upload/") == 2
    run(go())


def test_payload_changed_after_approval_is_not_sent(office, fake):
    async def go():
        job = await office.job()
        action = job["approval"]["actions"][1]
        office.db.update("actions", action["id"], payload={**action["payload"], "content": "tampered"})
        await office.api.post(f"/api/approvals/{job['approval']['id']}/approve")
        await office.settle()
        after = (await office.api.get(f"/api/jobs/{job['id']}")).json()
        assert after["state"] == "APPROVED" and "changed after approval" in after["approval"]["actions"][1]["error"]
        assert len(fake.files) == 1
    run(go())


def test_box_down_keeps_file_and_retry_delivers(office, fake):
    async def go():
        job = await office.job()
        fake.down.add("box")
        await office.api.post(f"/api/approvals/{job['approval']['id']}/approve")
        await office.settle()
        after = (await office.api.get(f"/api/jobs/{job['id']}")).json()
        assert after["state"] == "APPROVED" and "still waiting" in after["error"]
        assert [a["status"] for a in after["approval"]["actions"]] == ["DONE", "FAILED", "FAILED"]
        assert (await office.api.get(f"/api/deliverables/{after['deliverables'][0]['id']}")).status_code == 200
        fake.down.clear()
        await office.api.post(f"/api/jobs/{job['id']}/retry-delivery")
        await office.settle()
        assert (await office.api.get(f"/api/jobs/{job['id']}")).json()["state"] == "COMPLETED"
        assert fake.count("vectors/upsert") == 2  # Memory was not written a second time.
    run(go())


def test_memory_down_is_reported_and_work_continues(office, fake):
    fake.down.add("pinecone")

    async def go():
        job = await office.job()
        assert job["state"] == "AWAITING_APPROVAL"
        assert any(e["kind"] == "memory_unavailable" for e in job["events"])
    run(go())


@pytest.mark.parametrize("missing", ["tavily", "custom_api"])
def test_missing_connector_fails_honestly(office, fake, missing):
    fake.missing.add(missing)

    async def go():
        job = await office.job()
        assert job["state"] == "FAILED" and "not set up" in job["error"]
        assert not job["deliverables"] and not job["approval"]
    run(go())


def test_unreachable_worker_is_retried_then_failed(office):
    office.router.down.add("researcher")

    async def go():
        job = await office.job()
        task = next(t for t in job["tasks"] if t["step"] == "research")
        assert job["state"] == "FAILED" and task["state"] == "FAILED" and task["attempts"] == 2
        assert "Could not reach the Researcher" in job["error"]
        assert not any(t["worker"] == "editor" for t in job["tasks"])
    run(go())


def test_worker_boundaries(office):
    async def go():
        web = httpx.AsyncClient(transport=office.router)
        task = TaskRequest(task_id="t", job_id="j", kind="research", objective="x").model_dump()
        assert (await web.post("http://researcher/tasks", json=task)).status_code == 401
        wrong = {"Authorization": "Bearer editor-token"}
        assert (await web.post("http://researcher/tasks", json=task, headers=wrong)).status_code == 401
        assert (await web.post("http://editor/tasks", json=task, headers=wrong)).status_code == 403
        roles = {r: set(Registry(r).connectors) for r in ("researcher", "editor")}
        assert roles == {"researcher": {"groq", "tavily"}, "editor": {"groq"}}
    run(go())


def test_same_attempt_is_not_done_twice(office, fake):
    async def go():
        web = httpx.AsyncClient(transport=office.router, headers={"Authorization": "Bearer researcher-token"})
        task = TaskRequest(task_id="t1", job_id="j", kind="research", objective="x", payload={"today": "today"}).model_dump()
        for _ in range(3):
            assert (await web.post("http://researcher/tasks", json=task)).status_code == 202
        while (await web.get("http://researcher/tasks/t1:1")).json()["state"] == "RUNNING":
            await asyncio.sleep(0.01)
        assert fake.count("POST /tavily/id/search") == 3  # Three queries, once.
    run(go())


def test_restart_resumes_without_repeating_finished_work(office, fake):
    async def go():
        job = await office.job()
        office.db.update("jobs", job["id"], state="RUNNING")
        with office.db.tx() as c:
            c.execute("DELETE FROM tasks WHERE step IN ('draft', 'factcheck')")
        searches = fake.count("/search")
        again = Coordinator(office.db, office.registry, office.staff.dispatch)
        again.resume()
        await asyncio.gather(*again.running.values())
        assert fake.count("/search") == searches
        assert office.db.one("SELECT state FROM jobs")["state"] == "AWAITING_APPROVAL"
    run(go())


def test_daily_briefing_runs_once_a_day(office):
    async def go():
        first = (await office.api.post("/api/daily-brief")).json()
        await office.settle()
        second = (await office.api.post("/api/daily-brief")).json()
        assert first["created"] and not second["created"] and first["job_id"] == second["job_id"]
        job = (await office.api.get(f"/api/jobs/{first['job_id']}")).json()
        assert job["source"] == "schedule" and job["state"] == "AWAITING_APPROVAL"
        assert job["request"] == config.settings()["briefing"]["request"]
        assert job["approval"]["actions"][1]["payload"]["folder"] == "STAFF/Research/Daily"
    run(go())


def test_schedule_times():
    assert scheduler.cron("08:05") == "5 8 * * *"
    assert scheduler.cron_utc("08:00", "Africa/Lagos") == "0 7 * * *"
    assert scheduler.cron_utc("00:30", "Africa/Lagos") == "30 23 * * *"


def test_changes_need_sign_in(office):
    async def go():
        for method, path in [("POST", "/api/approvals/x/approve"), ("POST", "/api/approvals/x/reject"), ("PUT", "/api/settings"),
                             ("POST", "/api/agents/editor/check"), ("POST", "/api/jobs/x/retry-delivery"),
                             ("POST", "/api/connectors/check"), ("POST", "/api/daily-brief")]:
            assert (await office.guest.request(method, path, json={})).status_code == 401, path
        assert (await office.guest.post("/api/session", json={"password": "wrong"})).status_code == 401
        assert (await office.guest.post("/api/session", json={"password": "correct horse"})).status_code == 200
        assert (await office.guest.get("/api/session")).json()["can_edit"]
        assert (await office.guest.post("/api/jobs", json={"request": "Research Solana"})).status_code == 201
        await office.settle()
    run(go())


def test_settings_round_trip(office):
    async def go():
        s = (await office.api.get("/api/settings")).json()
        s.pop("schedule")
        s["profiles"].append({**s["profiles"][0], "id": "formal", "name": "Formal"})
        s["active_profile"] = "formal"
        assert (await office.api.put("/api/settings", json=s)).json()["active_profile"] == "formal"
        assert (await office.api.put("/api/settings", json={**s, "active_profile": "nope"})).status_code == 422
        s["briefing"]["timezone"] = "Mars/Base"
        assert (await office.api.put("/api/settings", json=s)).status_code == 422
    run(go())


def test_connector_health_combines_agents(office, fake):
    fake.missing.add("box")

    async def go():
        listing = {c["name"]: c for c in (await office.api.post("/api/connectors/check")).json()["connectors"]}
        assert listing["groq"]["status"] == "connected" and len(listing["groq"]["agents"]) == 3
        assert [a["agent"] for a in listing["tavily"]["agents"]] == ["researcher"]
        assert listing["box"]["status"] == "not_connected"
        assert listing["deepgram"]["status"] == "not_connected" and listing["deepgram"]["optional"]
    run(go())


def test_demo_mode_is_labelled_and_never_calls_out(tmp_path, fake):
    async def go():
        demo = Office(tmp_path, fake, mode="demo")
        job = await demo.job("Research five developments and write two X posts")
        assert job["mode"] == "demo" and job["state"] == "AWAITING_APPROVAL", job["error"]
        await demo.api.post(f"/api/approvals/{job['approval']['id']}/approve")
        await demo.settle()
        job = (await demo.api.get(f"/api/jobs/{job['id']}")).json()
        assert job["state"] == "COMPLETED" and all(a["result"]["simulated"] for a in job["approval"]["actions"])
        assert "DEMO MODE" in (await demo.api.get(f"/api/deliverables/{job['deliverables'][0]['id']}")).text
        assert not fake.calls
    run(go())


def test_only_the_bad_draft_is_rewritten(office, fake):
    good = {"format": "x_post", "text": "212 validators now run it.", "finding_ids": ["F1"]}
    bad = {"format": "x_post", "text": "It already has 5,000 validators.", "finding_ids": ["F1"]}
    fixed = {"format": "general", "text": "Forty merchants, no: 40 of them, take stablecoins in Lagos.", "finding_ids": ["F2"]}
    fake.scripts["Drafts"] = [{"drafts": [good, bad]}, {"drafts": [fixed]}]

    async def go():
        drafts = (await office.job())["result"]["drafts"]
        assert [d["text"] for d in drafts] == [good["text"], fixed["text"]] and drafts[1]["format"] == "x_post"
    run(go())


@pytest.mark.parametrize("request_,count", [
    ("create two natural X posts based on the research", 2), ("prepare two high-quality X posts in my style", 2),
    ("draft 3 tweets", 3), ("and one X post draft", 1), ("write a report", None)])
def test_requested_post_counts_win(request_, count):
    plan = {"content": [{"format": "x_post", "count": 1, "notes": ""}, {"format": "general", "count": 1, "notes": ""}]}
    after = exact_counts(plan, request_)["content"]
    assert after == ([{"format": "x_post", "count": count, "notes": ""}] if count else plan["content"])


def test_first_visitor_chooses_the_password_once(office):
    config.save_local({"password_hash": ""})

    async def go():
        assert (await office.guest.get("/api/session")).json()["needs_password"]
        assert (await office.guest.post("/api/session/setup", json={"password": "short"})).status_code == 422
        assert (await office.guest.post("/api/session/setup", json={"password": "a long password"})).status_code == 200
        assert (await office.guest.get("/api/session")).json()["can_edit"]
        assert (await office.guest.post("/api/session/setup", json={"password": "another password"})).status_code == 409
    run(go())


def test_plan_reads_naturally():
    assert tidy("research, 2 x x_post, 1 x report") == "research, 2 X posts, 1 report"


def test_two_posts_never_tell_the_same_story(office, fake):
    def post(text, finding):
        return {"format": "x_post", "text": text, "finding_ids": [finding]}
    fake.scripts["Drafts"] = [{"drafts": [post("212 validators run it.", "F1"), post("Now on 212 validators.", "F1")]},
                              {"drafts": [post("40 merchants in Lagos take stablecoins.", "F2")]}]

    async def go():
        assert [d["finding_ids"] for d in (await office.job())["result"]["drafts"]] == [["F1"], ["F2"]]
    run(go())


def test_browsers_always_check_for_a_new_page(office):
    async def go():
        assert (await office.guest.get("/")).headers["cache-control"] == "no-cache"
        assert (await office.guest.get("/api/health")).headers["cache-control"] == "no-store"
    run(go())


def test_spoken_version_is_made_played_and_delivered(office, fake):
    fake.missing.clear()

    async def go():
        s = (await office.api.get("/api/settings")).json()
        s.pop("schedule")
        assert s["audio"] == "off"
        await office.job()
        assert not fake.spoken
        await office.api.put("/api/settings", json={**s, "audio": "briefing"})
        await office.job()
        assert not fake.spoken  # An ordinary job is not a briefing.
        await office.api.put("/api/settings", json={**s, "audio": "all"})
        job = await office.job()
        assert "First: Client release" in fake.spoken[0] and "https://" not in fake.spoken[0]
        file = next(d for d in job["deliverables"] if d["kind"] == "audio")
        step = next(t for t in job["tasks"] if t["worker"] == "presenter")
        assert step["state"] == "COMPLETED" and any(e["message"] == "Presenter read the report aloud" for e in job["events"])
        await office.api.post("/api/connectors/check")
        team = {a["id"]: a for a in (await office.api.get("/api/agents")).json()}
        assert list(team) == ["coordinator", "researcher", "editor", "presenter"]
        assert team["presenter"]["completed"] == 1 and team["presenter"]["status"] == "idle"
        assert team["presenter"]["runner"] == team["coordinator"]["runner"]
        assert (await office.api.post("/api/agents/presenter/check")).json()["last_check"]["reachable"]
        url = f"/api/deliverables/{file['id']}"
        assert (await office.guest.get(url)).headers["content-type"] == "audio/mpeg"
        part = await office.guest.get(url, headers={"Range": "bytes=10-19"})
        assert part.status_code == 206 and len(part.content) == 10 and part.headers["content-range"] == "bytes 10-19/100"
        action = job["approval"]["actions"][-1]
        assert "content" not in action["payload"] and action["target"] == "Box / STAFF/Audio/Briefings"
        await office.api.post(f"/api/approvals/{job['approval']['id']}/approve")
        await office.settle()
        assert (await office.api.get(f"/api/jobs/{job['id']}")).json()["state"] == "COMPLETED" and len(fake.files) == 3
    run(go())


def test_speech_failure_does_not_stop_the_job(office, fake):
    fake.missing.clear()
    fake.down.add("deepgram")

    async def go():
        s = (await office.api.get("/api/settings")).json()
        s.pop("schedule")
        await office.api.put("/api/settings", json={**s, "audio": True})  # The older on/off form still works.
        job = await office.job()
        assert job["state"] == "AWAITING_APPROVAL" and any(e["kind"] == "audio_unavailable" for e in job["events"])
        assert next(t for t in job["tasks"] if t["worker"] == "presenter")["state"] == "FAILED"
    run(go())


def test_long_text_is_split_at_sentences():
    parts = split("A sentence of words. " * 200)
    assert len(parts) == 3 and all(len(p) <= 1900 and p.endswith(".") for p in parts)


# ---- Visitors without the password

def visitor(office):
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=office.app), base_url="http://testserver")


async def guest_job(office, who, request="Research Solana today and write five X posts"):
    answer = await who.post("/api/jobs", json={"request": request})
    assert answer.status_code == 201, answer.text
    await office.settle()
    return (await who.get(f"/api/jobs/{answer.json()['id']}")).json()


def test_a_visitor_can_run_and_approve_a_job_but_nothing_is_sent(office, fake):
    fake.missing.clear()

    async def go():
        s = (await office.api.get("/api/settings")).json()
        s.pop("schedule")
        assert (await office.api.put("/api/settings", json={**s, "audio": "all"})).status_code == 200
        fake.vectors[("research", "secret")] = {"text": "The owner's private note", "kind": "research"}
        job = await guest_job(office, office.guest)
        assert job["state"] == "AWAITING_APPROVAL", job["error"]
        assert job["source"] == "guest" and "guest" not in job
        assert len(job["result"]["drafts"]) <= 3 and job["approval"]["can_decide"]
        assert not fake.spoken and not fake.count("/query"), "No paid speech, and the owner's memory is not read"
        answer = await office.guest.post(f"/api/approvals/{job['approval']['id']}/approve")
        assert answer.status_code == 200
        await office.settle()
        done = (await office.guest.get(f"/api/jobs/{job['id']}")).json()
        assert done["state"] == "COMPLETED"
        assert done["approval"]["decided_via"] == "visitor"
        assert all(a["result"] == {"simulated": True} for a in done["approval"]["actions"])
        assert not fake.files and not fake.folders and len(fake.vectors) == 1
        # Even the owner approving a visitor's job sends nothing.
        other = await guest_job(office, office.guest)
        assert (await office.api.post(f"/api/approvals/{other['approval']['id']}/approve")).status_code == 200
        await office.settle()
        assert not fake.files and len(fake.vectors) == 1
    run(go())


def test_visitors_cannot_touch_or_see_each_other(office):
    async def go():
        a, b = visitor(office), visitor(office)
        mine = await guest_job(office, a)
        owners = await office.job()
        for who, job in ((b, mine), (a, owners), (b, owners)):
            for verb in ("approve", "reject"):
                assert (await who.post(f"/api/approvals/{job['approval']['id']}/{verb}")).status_code == 401
            assert (await who.post(f"/api/jobs/{job['id']}/retry-delivery")).status_code == 401
        assert (await a.post(f"/api/jobs/{owners['id']}/cancel")).status_code == 401
        assert (await b.post(f"/api/jobs/{mine['id']}/cancel")).status_code == 404
        # The visitor's work is hidden from everyone but the visitor and the owner.
        file = mine["deliverables"][0]["id"]
        for who, sees in ((a, True), (b, False), (visitor(office), False)):
            assert (await who.get(f"/api/jobs/{mine['id']}")).status_code == (200 if sees else 404)
            assert (await who.get(f"/api/deliverables/{file}")).status_code == (200 if sees else 404)
            for path in ("/api/jobs", "/api/activity?limit=100", "/api/deliverables", "/api/approvals?status=all",
                         "/api/agents/editor", "/api/agents/coordinator"):
                text = (await who.get(path)).text
                assert (mine["id"] in text) is sees, path
                assert owners["id"] in text, path
        listed = {x["job_id"]: x["can_decide"] for x in (await a.get("/api/approvals")).json()}
        assert listed == {mine["id"]: True, owners["id"]: False}
        assert [x["job_id"] for x in (await office.api.get("/api/approvals")).json()] == [owners["id"]]
        assert mine["id"] in (await office.api.get("/api/jobs")).text
        # A forged pass is worth nothing.
        real = a.cookies["staff_guest"]
        for fake_pass in (real[:-1] + ("0" if real[-1] != "0" else "1"), real.split(".")[0] + ".", "x.y", "."):
            forged = visitor(office)
            forged.cookies.set("staff_guest", fake_pass)
            assert (await forged.get(f"/api/jobs/{mine['id']}")).status_code == 404
        session = visitor(office)
        session.cookies.set("staff_session", real)
        assert not (await session.get("/api/session")).json()["can_edit"]
    run(go())


def test_visitor_limits(office):
    async def go():
        a = visitor(office)
        assert (await a.get("/api/session")).json()["guest"] == {"limit": 5, "left": 5, "mine_left": 5}
        assert (await a.post("/api/jobs", json={"request": "x" * 501})).status_code == 422
        for _ in range(5):
            await guest_job(office, a)
        assert (await a.get("/api/session")).json()["guest"]["left"] == 0
        refused = await a.post("/api/jobs", json={"request": "Research Solana"})
        assert refused.status_code == 429 and "your 5 jobs" in refused.json()["detail"]
        for _ in range(15):  # New browsers do not get around the daily total.
            await guest_job(office, visitor(office))
        assert (await visitor(office).post("/api/jobs", json={"request": "Research Solana"})).status_code == 429
        assert (await office.job())["state"] == "AWAITING_APPROVAL", "The owner is never limited"
        yesterday = "2020-01-01T00:00:00+00:00"
        with office.db.tx() as c:
            c.execute("UPDATE jobs SET created_at = ? WHERE guest IS NOT NULL", (yesterday,))
        assert (await a.get("/api/session")).json()["guest"]["left"] == 5
        # One at a time for a visitor, three at a time for all of them.
        first = (await a.post("/api/jobs", json={"request": "Research Solana"})).json()
        assert "still running" in (await a.post("/api/jobs", json={"request": "Research Solana"})).json()["detail"]
        for _ in range(2):
            assert (await visitor(office).post("/api/jobs", json={"request": "Research Solana"})).status_code == 201
        assert "busy" in (await visitor(office).post("/api/jobs", json={"request": "Research Solana"})).json()["detail"]
        assert (await a.post(f"/api/jobs/{first['id']}/cancel")).json()["state"] == "CANCELLED"
        await office.settle()
    run(go())


def test_an_older_database_gains_the_visitor_column(tmp_path):
    import sqlite3
    from app.db import SCHEMA, Database
    old = sqlite3.connect(tmp_path / "old.db")
    old.executescript(SCHEMA.replace(", guest TEXT", ""))
    old.execute("INSERT INTO jobs (id, request, state, mode, source, created_at) VALUES ('j', 'r', 'COMPLETED', 'live', 'user', 'x')")
    old.commit()
    old.close()
    for _ in range(2):
        assert Database(tmp_path / "old.db").one("SELECT * FROM jobs")["guest"] is None
