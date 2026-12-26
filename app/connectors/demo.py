"""DEMO MODE ONLY. Fixed sample data so the product can be tried without any account.

Every title says SAMPLE and every external action returns `simulated: true`. Live mode never
loads this module: a missing connector there is reported as missing.
"""
import re

from ..models import CheckResult, Drafts, Plan, Queries, RawResearch
from .base import Connector
from .box import Box
from .pinecone import Pinecone
from .tavily import Tavily

SAMPLES = [
    ("SAMPLE: Validator client reaches testnet", "Example Labs said its sample validator client is now running on 42 testnet nodes."),
    ("SAMPLE: Wallet adds spending limits", "The sample wallet now lets people set a daily limit of $50 before a second approval is needed."),
    ("SAMPLE: Grants round opens", "The sample foundation opened a grants round with $250,000 for developer tools."),
    ("SAMPLE: Explorer ships alerts", "The sample explorer shipped account alerts that arrive within 5 seconds of a transfer."),
    ("SAMPLE: Conference dates set", "Organisers of the sample conference confirmed a three-day event with 80 talks."),
]


class Demo:
    async def health(self) -> dict:
        return {"name": self.name, "label": self.label, "capability": self.capability,
                "optional": self.spec.get("optional", False), "status": "demo", "detail": "Sample data. Not connected."}


class GroqDemo(Demo, Connector):
    async def complete(self, system, user, shape, *, tier="strong", max_tokens=0):
        return getattr(self, f"_{shape.__name__.lower()}")(user), "demo"

    def _plan(self, user):
        posts = re.search(r"\b(one|two|three|\d)\b[^.]*?\bposts?\b", user.lower())
        count = {"one": 1, "two": 2, "three": 3}.get(posts[1], 0) or int(posts[1]) if posts else 0
        return Plan(title="SAMPLE: ecosystem briefing", objective="Show how STAFF works using sample data",
                    research_topic="sample", content=[{"format": "x_post", "count": min(count, 5)}] if count else [])

    def _queries(self, user):
        return Queries(queries=["sample query"])

    def _rawresearch(self, user):
        return RawResearch(
            executive_summary="SAMPLE DATA. Five made-up developments that show the shape of a real report.",
            findings=[{"title": t, "summary": s, "source_ids": [f"S{i}"], "quote": s, "event_date": None,
                       "confidence": 0.9} for i, (t, s) in enumerate(SAMPLES, 1)],
            opportunities=[{"title": f"SAMPLE: opportunity {i}", "why": SAMPLES[i - 1][1], "finding_numbers": [i]}
                           for i in (1, 2, 3)],
            unresolved_questions=["SAMPLE: what a real report leaves open"], content_angles=["SAMPLE: angle"])

    def _drafts(self, user):
        orders = re.findall(r"- (\d) x (\w+):", user)
        return Drafts(drafts=[{"format": f, "title": f"SAMPLE draft {n + 1}", "text": f"SAMPLE. {SAMPLES[n % 5][1]}",
                               "finding_ids": [f"F{n % 5 + 1}"], "rationale": "Sample."}
                              for n, f in enumerate(f for c, f in orders for _ in range(int(c)))])

    def _checkresult(self, user):
        return CheckResult(checks=[])


class TavilyDemo(Demo, Tavily):
    async def search(self, query, recency, limit):
        return [{"title": t, "url": f"https://example.com/sample-{i}", "text": s, "published": None, "score": 1 - i / 10}
                for i, (t, s) in enumerate(SAMPLES, 1)]


class PineconeDemo(Demo, Pinecone):
    async def search(self, text, namespace, limit=5, where=None):
        return []

    async def execute(self, action):
        return {"simulated": True, "stored": 0}


class BoxDemo(Demo, Box):
    async def execute(self, action):
        return {"simulated": True, "name": action["payload"]["filename"], "folder": action["payload"]["folder"]}
