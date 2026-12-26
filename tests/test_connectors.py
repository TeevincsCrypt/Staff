import asyncio

import httpx
import pytest

from app import grounding
from app.connectors.gateway import ConnectorError, Gateway
from app.connectors.registry import Registry
from app.models import Queries


def registry(fake, role="coordinator"):
    return Registry(role, Gateway(httpx.AsyncClient(transport=httpx.MockTransport(fake))), "live")


def test_memory_round_trip_and_namespaces(fake):
    memory = registry(fake).capability("memory")

    async def go():
        meta = {"job_id": "j", "source": "s", "created_at": "now", "category": "research", "confidence": 0.9}
        assert await memory.upsert([{"id": "a", "text": "fact", "metadata": meta}], "research") == 1
        assert (await memory.search("fact", "research", where={"category": {"$eq": "research"}}))[0]["text"] == "fact"
        assert await memory.search("fact", "research", where={"category": {"$eq": "x_post"}}) == []
        assert await memory.search("fact", "writing") == []
    asyncio.run(go())


def test_memory_index_is_verified(fake):
    memory = registry(fake).capability("memory")
    fake.index_ready = False

    async def go():
        assert (await memory.health())["status"] == "error"
        assert await memory.setup() == "created"
        assert await memory.setup() == "already exists"
        assert (await memory.health())["status"] == "connected"
    asyncio.run(go())


def test_box_never_overwrites(fake):
    box = registry(fake).capability("delivery")

    async def go():
        first = await box.upload("STAFF/Research", "a.md", b"one", "text/markdown")
        same = await box.upload("STAFF/Research", "a.md", b"one", "text/markdown")
        other = await box.upload("STAFF/Research", "a.md", b"two", "text/markdown")
        assert first["file_id"] == same["file_id"] != other["file_id"]
        assert other["name"] == "a (2).md" and len(fake.folders) == 2
    asyncio.run(go())


def test_model_repair_and_fallback(fake):
    llm = registry(fake).capability("llm")

    async def go():
        fake.scripts["Queries"] = ["not json", {"queries": ["fixed"]}]
        assert (await llm.complete("s", "u", Queries))[0].queries == ["fixed"]
        busy = httpx.Response(429, json={"error": {"message": "slow down"}}, headers={"retry-after": "900"})
        fake.scripts["Queries"] = [busy, {"queries": ["second model"]}]
        answer, model = await llm.complete("s", "u", Queries)
        assert answer.queries == ["second model"] and model == "qwen/qwen3.8-27b"
        fake.scripts["Queries"] = [httpx.Response(429, json={}, headers={"retry-after": "900"}) for _ in range(3)]
        with pytest.raises(ConnectorError) as error:
            await llm.complete("s", "u", Queries)
        assert error.value.kind == "rate_limited"
    asyncio.run(go())


@pytest.mark.parametrize("text,evidence,expected", [
    ("Up 12% to $3.5 billion", "rose 12 percent to $3.5bn", []),
    ("Raised $5M", "raised $5 million", []),
    ("Raised $6M", "raised $5 million", ["6m"]),
    ("1. First\n2. Second", "", []),
    ("1/ Thread\n\n2/ More", "", []),
    ("Over 1,200 nodes", "1200 nodes", []),
    ("Version 1.20", "version 1.2", []),
    ("212 validators", "about 212k validators", ["212"]),
    ("25k staked, 1.5k nodes, 250k users", "25,000 staked, 1,500 nodes and 250,000 users", []),
    ("900 validators", "about 212 validators", ["900"]),
])
def test_figures(text, evidence, expected):
    assert grounding.unsupported_numbers(text, evidence) == expected


def test_quotes_and_lengths():
    assert grounding.quote_in("“The team’s client  shipped today”", "Yes: The team's client shipped today, they said.")
    assert not grounding.quote_in("The team's client shipped yesterday", "The team's client shipped today")
    assert not grounding.quote_in("The team", "The team")
    assert grounding.x_length("see https://example.com/a/very/long/path/indeed") == 27
    post = {"format": "x_post", "text": "a" * 281}
    assert "281 characters" in grounding.format_problems(post, [])[0]
    assert grounding.format_problems({"format": "x_post", "text": "Unlock it"}, ["unlock"])
    assert not grounding.format_problems({"format": "x_post", "text": "It was unlocked"}, ["unlock"])


def test_misquotes_recover_the_real_sentence():
    source = "Intro here. The client reached 86 days with over 100 million non-vote transactions. More text."
    fixed = grounding.closest_sentence("The client reached 86 days with 100 million non\u2011vote transactions this year", source)
    assert fixed == "The client reached 86 days with over 100 million non-vote transactions."
    assert grounding.closest_sentence("Completely different words about something else entirely", source) == ""


@pytest.mark.parametrize("text,bad", [
    ("Watch the order books and consider adding liquidity.", True), ("Think about exposure.", True),
    ("Time to buy SOL", True), ("The team added liquidity pools for buyers.", False),
    ("Long queues formed at the event", False), ("The proposal could cut fees", False)])
def test_financial_advice_is_blocked(text, bad):
    assert bool(grounding.format_problems({"format": "x_post", "text": text}, [])) is bad
