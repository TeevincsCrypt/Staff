"""Builds the files. The report is rendered from verified data, not written by a model."""
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from ..db import new_id, now


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60].rstrip("-") or "untitled"


def filename(title: str, kind: str, job_id: str, timezone: str, ext: str = "md") -> str:
    stamp = datetime.now(ZoneInfo(timezone)).strftime("%Y-%m-%d_%H%M")
    return f"{stamp}_{slug(title)}_{kind}_{job_id[-4:]}.{ext}"


def research_report(title: str, request: str, r: dict, mode: str) -> str:
    out = [f"# {title}", ""]
    if mode == "demo":
        out += ["> **DEMO MODE. This report uses sample data, not real research.**", ""]
    out += [f"_Prepared by STAFF on {now()[:16].replace('T', ' ')} UTC_", "", f"**Request:** {request}", "",
            "## Executive summary", "", r["executive_summary"], "", "## Key findings", ""]
    for f in r["findings"]:
        state = "quote verified against source" if f["verified"] else "not verified, treat with care"
        out += [f"### {f['id']}. {f['title']}", "", f["summary"], "",
                f"- **Type:** {f['kind']} ({state})", f"- **Confidence:** {f['confidence']:.0%}"]
        if f["event_date"]:
            out.append(f"- **Event date:** {f['event_date']}")
        if f["evidence"]:
            out.append(f"- **Evidence:** “{f['evidence']}”")
        out += [f"- **Source:** [{s['title']}]({s['url']})" + (f", published {s['published']}" if s["published"] else "")
                for s in f["sources"]] + [""]
    if r["opportunities"]:
        out += ["## Opportunities", ""] + [
            f"{i}. **{o['title']}** — {o['why']}" + (f" ({', '.join(o['finding_ids'])})" if o["finding_ids"] else "")
            for i, o in enumerate(r["opportunities"], 1)] + [""]
    for heading, key in (("Unresolved questions", "unresolved_questions"), ("Content angles", "content_angles"),
                         ("Research notes", "notes")):
        if r.get(key):
            out += [f"## {heading}", ""] + [f"- {x}" for x in r[key]] + [""]
    return "\n".join(out)


def content_file(title: str, drafts: list[dict], findings: list[dict], mode: str) -> str:
    by_id = {f["id"]: f for f in findings}
    out = [f"# {title}: drafts", ""]
    if mode == "demo":
        out += ["> **DEMO MODE. Sample content.**", ""]
    for i, d in enumerate(drafts, 1):
        out += [f"## {i}. {d['title'] or d['format'].replace('_', ' ').capitalize()}", "", d["text"], ""]
        if d["rationale"]:
            out += [f"_Why this works: {d['rationale']}_", ""]
        sources = [s for x in d["finding_ids"] if x in by_id for s in by_id[x]["sources"]]
        out += [f"- Source: [{s['title']}]({s['url']})" for s in sources]
        out += [f"- Check before posting: {flag}" for flag in d.get("flags", [])] + [""]
    return "\n".join(out)


def deliverable(job_id: str, kind: str, title: str, name: str, content: str, summary: str,
                mime: str = "text/markdown") -> dict:
    return {"id": new_id("dlv"), "job_id": job_id, "kind": kind, "title": title, "filename": name, "mime": mime,
            "summary": summary, "content": content, "created_at": now()}


def spoken(title: str, research: dict) -> str:
    """The report as someone would read it out: no links, IDs or percentages of confidence."""
    order = ["First", "Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh", "Eighth"]
    end = lambda text: text.strip() if text.strip().endswith((".", "!", "?")) else text.strip() + "."
    lines = [end(title), end(research["executive_summary"])]
    for word, f in zip(order, research["findings"]):
        lines.append(f"{word}: {end(f['title'])} {end(f['summary'])}" + ("" if f["verified"] else " This one could not be verified."))
    if research["opportunities"]:
        lines.append("Now, the opportunities.")
        lines += [end(o["title"]) for o in research["opportunities"]]
    lines.append("That is everything. The sources are in the written report.")
    return " ".join(lines)
