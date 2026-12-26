"""The Editor: writes only from the research it is handed."""
import json

from .. import config
from ..models import Drafts, TaskRequest

GUIDE = {
    "x_post": "One X post, at most 260 characters including spaces. No hashtags unless the profile asks for them.",
    "x_thread": "An X thread of 3-6 posts separated by blank lines, each at most 260 characters.",
    "announcement": "A project announcement of 80-150 words.",
    "marketing_brief": "A brief with goal, audience, key message, proof points and next steps.",
    "summary": "A plain summary of 100-180 words.",
    "daily_report": "A digest of 120-200 words that a busy reader can scan.",
    "content_calendar": "A 7-day calendar, one line per day: day, format, idea.",
    "meme_concept": "A meme concept: the format, the text on it, and why it lands.",
    "short_script": "A 30-45 second spoken script.",
    "general": "Whatever format best fits the request.",
}


def compact(findings: list[dict]) -> str:
    return "\n".join(
        f"{f['id']} [{f['kind']}, {'quote verified' if f['verified'] else 'UNVERIFIED'}] {f['title']}: {f['summary']}"
        + (f' Quote: "{f["evidence"][:240]}"' if f["evidence"] else "")
        + (f" Date: {f['event_date']}" if f.get("event_date") else "") for f in findings)


async def draft(task: TaskRequest, registry) -> dict:
    p = task.payload
    profile = p["profile"]
    order = "\n".join(f"- {i['count']} x {i['format']}: {GUIDE[i['format']]} {i.get('notes', '')}" for i in p["content"])
    examples = "\n---\n".join(e["text"][:500] for e in p.get("examples", [])[:3])
    voice = json.dumps({k: v for k, v in profile.items() if k not in ("id", "examples") and v}, ensure_ascii=False)
    own = "\n---\n".join(profile.get("examples", [])[:4])
    parts = [
        f"Today is {p['today']}. The user asked: {p['request']}",
        f"Write these, in this order, as separate drafts:\n{order}",
        f"WRITING PROFILE\n{voice}",
        f"WRITING THE USER LIKES (match the style, never reuse the facts)\n{own}\n---\n{examples}" if own or examples else "",
        f"RESEARCH (the only facts you may use)\n{compact(p['findings'])}" if p["findings"]
        else "No research was requested. Use only facts the user stated in the request.",
        "OPPORTUNITIES\n" + "\n".join(f"- {o['title']}: {o['why']}" for o in p["opportunities"]) if p.get("opportunities")
        and any(not i["format"].startswith("x_") for i in p["content"]) else "",
        "ALREADY WRITTEN (use a different finding or angle)\n" + "\n".join(p["kept"]) if p.get("kept") else "",
    ]
    if p.get("feedback"):
        previous = "\n\n".join(f"DRAFT {i}\n{d['text']}" for i, d in enumerate(p["previous"], 1))
        parts.append(f"REVISE your previous drafts and return all of them.\n{previous}\n\nPROBLEMS TO FIX\n{p['feedback']}")
    result, model = await registry.capability("llm").complete(
        config.prompt("editor.md"), "\n\n".join(filter(None, parts)), Drafts, max_tokens=2600)
    return {"drafts": [d.model_dump() for d in result.drafts], "model": model}


HANDLERS = {"draft": draft}
