# STAFF

**Your personal AI department.** Give it a job; a Coordinator, a Researcher and an Editor, each on its own Fly.io Sprite, do the work. Nothing leaves until you approve it.

Built for Fly.io Hack-mas 2026. [See it live](https://staff-coordinator-cakbk.sprites.app).

```
You ─▶ Coordinator ─▶ Researcher ─▶ Editor ─▶ fact-check ─▶ YOU APPROVE ─▶ Pinecone memory + Box files
        (plans)        (live web)    (writes)   (Researcher)
```

## What it does

Ask for: *"Research five interesting Solana developments from today. Identify the three most important opportunities and create two natural X posts based on the research."*

1. The **Coordinator** plans the job, looks up related memories and assigns tasks over a private network.
2. The **Researcher** searches the live web. Each finding needs a source it really read. Quotes are looked up in the source text by code, and findings with figures the source lacks are dropped.
3. The **Editor** writes in your chosen style, using only those findings.
4. The Researcher fact-checks the drafts with a different model. Problem drafts go back, up to twice; drafts with unsupported figures are removed.
5. You see the exact files and memories, then **approve or reject**. Only then does anything go to Box or Pinecone.

Every morning at 08:00 (Africa/Lagos, adjustable) a Fly.io automation wakes the Coordinator and prepares a briefing the same way.

## Sprites 2 features used

| Feature | Use |
|---|---|
| Checkpoints and forks | One clean `golden` checkpoint; the Researcher and Editor are forks of it |
| Service grants | Only the Coordinator can call the workers. The Editor cannot reach the Researcher at all |
| Connector gateway | Groq, Tavily, Pinecone and Box, with no keys on any Sprite |
| Connector access rules | The Editor sees only Groq; only the Researcher can search; only the Coordinator can write |
| Network policy | Every Sprite is denied the public internet |
| Automations | The morning briefing, on the Coordinator only |
| Persistent disk and sleep | State survives sleep; an idle dashboard makes no requests, so Sprites can sleep |

## Try it without any account

```bash
bash scripts/demo.sh
```

Open http://localhost:8080. This is **demo mode**: sample data, labelled on every page and file. Live mode never falls back to it.

## Run it for real

See [DEPLOYMENT.md](DEPLOYMENT.md). It takes three scripts and fits the Fly.io Free plan's three Sprites.

## Command line

On the Coordinator (`fly sprites exec -o YOUR_ORG -s staff-coordinator -- staff ...`):

| Command | |
|---|---|
| `staff run "..."` | Start a job and follow it |
| `staff jobs`, `staff job ID` | List jobs, follow one |
| `staff agents` | The team and what they did |
| `staff approvals`, `staff approve ID`, `staff reject ID` | Decide |
| `staff connectors` | Test every connector live |
| `staff daily-brief`, `staff schedule` | Run today's briefing, show the automation |

## Tests

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt && .venv/bin/python -m pytest
```

These use a simulated gateway. `scripts/live-check.sh` runs read-only checks against the real Sprites. Results are in [BUILD_STATUS.md](BUILD_STATUS.md).

More: [Architecture](ARCHITECTURE.md) · [Connectors](CONNECTORS.md) · [Security](SECURITY.md) · [Demo script](DEMO.md) · [Submission](HACKATHON_SUBMISSION.md)
