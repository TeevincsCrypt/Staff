"""Runs the real adapters, workers and Coordinator against a simulated connector gateway."""
import asyncio
import hashlib
import json
import re

import httpx
import pytest

from app import config
from app.connectors.gateway import BASE, Gateway
from app.connectors.registry import Registry
from app.coordinator import auth
from app.coordinator.api import create_app
from app.db import Database
from app.workers.server import create_worker

SOURCES = [
    ("Client release", "The Firedancer team released version 1.2 on 25 December, and 212 validators now run it.", "https://news.test/client"),
    ("Payments pilot", "Acme Pay began a stablecoin payments pilot in Lagos with 40 merchants this week.", "https://news.test/pilot"),
    ("Grant program", "The foundation opened a $2 million grant program for open-source developer tools.", "https://news.test/grants"),
    ("Outage review", "Engineers published a review of the 14 minute slowdown that hit the network on Tuesday.", "https://news.test/outage"),
]


class FakeGateway:
    """Answers like the Sprites gateway and the services behind it, and records every call."""

    def __init__(self):
        self.calls, self.files, self.folders, self.vectors = [], {}, {}, {}
        self.down, self.missing = set(), {"deepgram"}
        self.spoken = []
        self.index_ready, self.posts, self.scripts = True, None, {}

    def count(self, text):
        return sum(text in c for c in self.calls)

    def __call__(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path.removeprefix("/v1/gateway")
        self.calls.append(f"{request.method} {path}")
        assert "authorization" not in request.headers, "No credential may be sent from a Sprite"
        if path == "/list":
            every = [("custom_api", "api.groq.com"), ("tavily", "api.tavily.com"), ("pinecone", "api.pinecone.io"), ("box", "api.box.com"),
                     ("deepgram", "api.deepgram.com")]
            return httpx.Response(200, json={"restricted": [], "available": [], "connections": [
                {"provider": p, "upstream_host": h, "gateway_base_url": f"{BASE}/{p}/id"} for p, h in every if p not in self.missing]})
        provider, rest = path.strip("/").split("/id", 1)
        if provider in self.down:
            return httpx.Response(503, json={"error": "service down"})
        return getattr(self, provider)(request, rest)

    # ---- Groq
    def custom_api(self, request, path):
        if path == "/models":
            return httpx.Response(200, json={"data": [{"id": "openai/gpt-oss-120b"}]})
        body = json.loads(request.content)
        system, user = body["messages"][0]["content"], body["messages"][1]["content"]
        shape = re.search(r'"title":"(Plan|Queries|RawResearch|Drafts|CheckResult)","type":"object"\}$', system)[1]
        script = self.scripts.get(shape)
        answer = script.pop(0) if script else getattr(self, shape.lower())(user)
        if isinstance(answer, httpx.Response):
            return answer
        return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {
            "content": answer if isinstance(answer, str) else json.dumps(answer)}}]})

    def plan(self, user):
        return {"title": "Solana today", "objective": "Report on Solana", "research_topic": "Solana", "recency": "day",
                "finding_count": 3, "opportunity_count": 2, "content": [{"format": "x_post", "count": 2}]}

    def queries(self, user):
        return {"queries": ["solana news", "solana grants", "solana payments"]}

    def rawresearch(self, user):
        ids = {url: n for n, url in enumerate(re.findall(r"^\[S\d+\] (.+?) \|", user, re.M), 1)}
        return {"executive_summary": "Three things changed.", "findings": [
            {"title": t, "summary": s, "source_ids": [f"S{ids[t]}"], "quote": s[:60], "confidence": 0.9} for t, s, _ in SOURCES[:3]],
            "opportunities": [{"title": "Apply", "why": "The program is open now.", "finding_numbers": [3]}]}

    def drafts(self, user):
        return {"drafts": self.posts or [
            {"format": "x_post", "title": "Client", "text": "212 validators now run Firedancer 1.2.", "finding_ids": ["F1"], "rationale": "News"},
            {"format": "x_post", "title": "Pilot", "text": "Acme Pay is testing stablecoin payments with 40 merchants in Lagos.", "finding_ids": ["F2"]}]}

    def checkresult(self, user):
        return {"checks": []}

    # ---- Tavily
    def tavily(self, request, path):
        return httpx.Response(200, json={"results": [
            {"title": t, "content": s, "url": u, "score": 0.9, "published_date": "2026-12-26"} for t, s, u in SOURCES]})

    # ---- Pinecone
    def pinecone(self, request, path):
        body = json.loads(request.content or b"{}")
        if path == "/indexes" and request.method == "GET":
            return httpx.Response(200, json={"indexes": [{"name": "staff-memory", "dimension": 1024, "status": {"ready": True}}]
                                             if self.index_ready else []})
        if path == "/indexes":
            self.index_ready = True
            return httpx.Response(201, json={})
        if path == "/embed":
            return httpx.Response(200, json={"data": [{"values": [0.1] * body["parameters"]["dimension"]} for _ in body["inputs"]]})
        if path.endswith("/upsert"):
            for v in body["vectors"]:
                assert len(v["values"]) == 1024
                self.vectors[(body["namespace"], v["id"])] = v["metadata"]
            return httpx.Response(200, json={"upsertedCount": len(body["vectors"])})
        if path.endswith("/query"):
            return httpx.Response(200, json={"matches": [
                {"id": i, "score": 0.8, "metadata": m} for (ns, i), m in self.vectors.items()
                if ns == body["namespace"] and all(m.get(k) == v["$eq"] for k, v in body.get("filter", {}).items())]})
        return httpx.Response(200, json={"totalVectorCount": len(self.vectors)})

    # ---- Deepgram
    def deepgram(self, request, path):
        text = json.loads(request.content)["text"]
        assert path == "/v1/speak" and 0 < len(text) <= 2000
        self.spoken.append(text)
        return httpx.Response(200, content=b"\xff\xf3" + bytes(98))

    # ---- Box
    def box(self, request, path):
        if path == "/upload/files/content":
            text = request.content
            attributes = json.loads(re.search(rb'name="attributes"\r\n\r\n(.+?)\r\n', text)[1])
            content = re.search(rb'name="file".*?\r\n\r\n(.*)\r\n--', text, re.S)[1]
            assert text.index(b'name="attributes"') < text.index(b'name="file"')
            key, sha = (attributes["parent"]["id"], attributes["name"]), hashlib.sha1(content).hexdigest()
            if key in self.files:
                return httpx.Response(409, json={"context_info": {"conflicts": {"id": self.files[key][0], "sha1": self.files[key][1]}}})
            self.files[key] = (str(9000 + len(self.files)), sha)
            return httpx.Response(201, json={"entries": [{"id": self.files[key][0]}]})
        if path == "/2.0/folders":
            body = json.loads(request.content)
            folder = str(100 + len(self.folders))
            self.folders[(body["parent"]["id"], body["name"])] = folder
            return httpx.Response(201, json={"id": folder})
        parent = re.match(r"/2.0/folders/(\d+)/items", path)[1]
        items = [{"id": i, "name": n, "type": "folder"} for (p, n), i in self.folders.items() if p == parent]
        return httpx.Response(200, json={"entries": items, "total_count": len(items)})


class Router(httpx.AsyncBaseTransport):
    """Routes private hostnames to in-process worker services."""

    def __init__(self, apps):
        self.routes = {host: httpx.ASGITransport(app=app) for host, app in apps.items()}
        self.down, self.seen = set(), []

    async def handle_async_request(self, request):
        self.seen.append((request.url.host, request.method, request.url.path))
        if request.url.host in self.down:
            raise httpx.ConnectError("asleep forever")
        return await self.routes[request.url.host].handle_async_request(request)


class Office:
    """One Coordinator and two workers, each with its own database, as on three Sprites."""

    def __init__(self, tmp, fake, mode="live"):
        self.fake, self.tmp = fake, tmp
        self.peers = {r: {"url": f"http://{r}", "token": f"{r}-token"} for r in ("researcher", "editor")}
        self.dbs = {r: Database(tmp / f"{r}.db") for r in ("coordinator", "researcher", "editor")}

        def registry(role):
            return Registry(role, Gateway(httpx.AsyncClient(transport=httpx.MockTransport(fake))), mode)

        self.workers = {r: create_worker(r, token=p["token"], db=self.dbs[r], registry=registry(r)) for r, p in self.peers.items()}
        self.router = Router(self.workers)
        self.registry = registry("coordinator")
        self.db = self.dbs["coordinator"]
        self.app = create_app(self.db, self.registry, self.peers, httpx.AsyncClient(transport=self.router), poll=0.01)
        self.staff = self.app.state.staff
        self.api = httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://testserver",
                                     headers={"Authorization": "Bearer cli-token"})
        self.guest = httpx.AsyncClient(transport=httpx.ASGITransport(app=self.app), base_url="http://testserver")

    async def settle(self):
        while self.staff.running:
            await asyncio.gather(*self.staff.running.values(), return_exceptions=True)

    async def job(self, request="Research Solana today and write two X posts"):
        created = (await self.api.post("/api/jobs", json={"request": request})).json()
        await self.settle()
        return (await self.api.get(f"/api/jobs/{created['id']}")).json()


@pytest.fixture
def fake():
    return FakeGateway()


@pytest.fixture(autouse=True)
def state(tmp_path, monkeypatch):
    monkeypatch.setenv("STAFF_STATE", str(tmp_path / "state"))
    monkeypatch.setenv("STAFF_ROLE", "coordinator")
    auth._failures.clear()
    config.save_local({"cli_token": "cli-token", "session_secret": "s", "password_hash": auth.hash_password("correct horse")})


@pytest.fixture
def office(tmp_path, fake):
    return Office(tmp_path, fake)
