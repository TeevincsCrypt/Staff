"""The `staff` command. It talks to the Coordinator on the same machine."""
import argparse
import asyncio
import getpass
import json
import os
import secrets
import sys
import time

import httpx

from . import config

URL = os.environ.get("STAFF_URL", "http://127.0.0.1:8080")
WAITING = ("PENDING", "RUNNING")


def call(method: str, path: str, **kwargs):
    token = os.environ.get("STAFF_TOKEN") or config.local().get("cli_token", "")
    for attempt in range(8):  # The service may still be starting after a wake-up.
        try:
            response = httpx.request(method, URL + path, headers={"Authorization": f"Bearer {token}"}, timeout=120, **kwargs)
            break
        except httpx.ConnectError:
            if attempt == 7:
                sys.exit("The Coordinator is not running here. Use this command on the staff-coordinator Sprite.")
            time.sleep(1.5)
    if response.is_error:
        try:
            detail = response.json()["detail"]
        except (ValueError, KeyError):
            detail = response.text[:300]
        sys.exit(f"Error: {detail}")
    return response.json()


def follow(job_id: str) -> int:
    """Print real events as they happen until the job needs a person or ends."""
    seen = 0
    while True:
        job = call("GET", f"/api/jobs/{job_id}")
        for event in job["events"]:
            if event["id"] > seen:
                print(f"  {event['at'][11:19]}  {event['message']}", flush=True)
                seen = event["id"]
        approved_running = job["state"] == "APPROVED" and any(
            a["status"] in ("PENDING", "EXECUTING") for a in (job["approval"] or {}).get("actions", []))
        if job["state"] not in WAITING and not approved_running:
            break
        time.sleep(1.5)
    print(f"\n{job['title'] or job_id}: {job['state']}" + (f"\n{job['error']}" if job["error"] else ""))
    for f in job["deliverables"]:
        link = (f["delivery"] or {}).get("url")
        print(f"  file  {f['filename']}" + (f"  {link}" if link else ""))
    if job["state"] == "AWAITING_APPROVAL":
        print(f"\nReview:  staff approvals\nApprove: staff approve {job['approval']['id']}")
    return 1 if job["state"] == "FAILED" else 0


def table(rows: list[tuple]) -> None:
    widths = [max(len(str(r[i])) for r in rows) for i in range(len(rows[0]))] if rows else []
    for row in rows:
        print("  ".join(str(c).ljust(w) for c, w in zip(row, widths)).rstrip())


def show_approval(a: dict) -> None:
    print(f"{a['id']}  {a['summary']}  (expires {a['expires_at'][:16]} UTC)")
    for x in a["actions"]:
        print(f"  - {x['target']}: {x['summary']}")
        content = x["payload"].get("content")
        if content and x["payload"].get("encoding") != "hex":
            print("\n".join("      " + line for line in content.splitlines()))


def main() -> int:
    parser = argparse.ArgumentParser(prog="staff", description="Your personal AI department.")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="Give your staff a job")
    run.add_argument("request")
    run.add_argument("--no-wait", action="store_true")
    for name, text in (("jobs", "List jobs"), ("agents", "Show the team"), ("approvals", "Show what needs a decision"),
                       ("connectors", "Test every connector"), ("daily-brief", "Run today's briefing"),
                       ("setup-memory", "Create the Pinecone index"), ("schedule", "Show the daily automation")):
        sub.add_parser(name, help=text)
    for name in ("approve", "reject"):
        p = sub.add_parser(name, help=f"{name.capitalize()} a request")
        p.add_argument("approval_id")
        if name == "reject":
            p.add_argument("--reason")
    p = sub.add_parser("job", help="Follow one job")
    p.add_argument("job_id")
    p = sub.add_parser("set-password", help="Set the dashboard password")
    p.add_argument("--stdin", action="store_true", help="Read it from standard input")
    p = sub.add_parser("configure", help="Used by scripts/provision.sh: merge JSON from standard input into local.json")
    args = parser.parse_args()

    match args.command:
        case "run":
            job = call("POST", "/api/jobs", json={"request": args.request})
            print(f"Job {job['id']}")
            return 0 if args.no_wait else follow(job["id"])
        case "job":
            return follow(args.job_id)
        case "daily-brief":
            answer = call("POST", "/api/daily-brief")
            print(f"Job {answer['job_id']}" + ("" if answer["created"] else " (today's briefing already exists)"))
            return follow(answer["job_id"])
        case "jobs":
            table([(j["id"], j["state"], j["created_at"][:16], j["title"] or j["request"][:60]) for j in call("GET", "/api/jobs")]
                  or [("No jobs yet.",)])
        case "agents":
            table([(a["name"], a["status"], f"{a['completed']} done", f"{a['failed']} failed",
                    (a["runner"] or {}).get("sprite") or "") for a in call("GET", "/api/agents")])
        case "approvals":
            pending = call("GET", "/api/approvals")
            for a in pending:
                show_approval(a)
            if not pending:
                print("Nothing needs your approval.")
        case "approve":
            return follow(call("POST", f"/api/approvals/{args.approval_id}/approve")["job_id"])
        case "reject":
            call("POST", f"/api/approvals/{args.approval_id}/reject", json={"reason": args.reason})
            print("Rejected. Nothing was sent.")
        case "connectors":
            data = call("POST", "/api/connectors/check")
            table([(c["label"], c["status"], ", ".join(a["agent"] for a in c["agents"]), c["detail"]) for c in data["connectors"]])
        case "schedule":
            print(json.dumps(call("GET", "/api/settings")["schedule"], indent=2))
        case "setup-memory":
            from .connectors.registry import Registry
            print("Pinecone index:", asyncio.run(Registry("coordinator").capability("memory").setup()))
        case "set-password":
            from .coordinator.auth import hash_password
            password = sys.stdin.readline().strip() if args.stdin else getpass.getpass("New dashboard password: ")
            if len(password) < 10:
                sys.exit("Use at least 10 characters.")
            config.save_local({"password_hash": hash_password(password),
                               "session_secret": config.local().get("session_secret") or secrets.token_hex(32)})
            print("Password set.")
        case "configure":
            config.save_local(json.load(sys.stdin))
            print(f"Configured as {config.role()}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
