# Architecture

```
 Browser ── Fly.io sign-in ──▶ staff-coordinator            (dashboard, API, SQLite, approvals, automation)
                                 │ service grant + token        │ gateway: Groq, Pinecone, Box
                    ┌────────────┴────────────┐
                    ▼                         ▼
             staff-researcher            staff-editor
             gateway: Groq, Tavily       gateway: Groq
```

All three Sprites run the same code from `/opt/staff`. `storage/local.json`, written after the fork, gives each its role.

The Presenter is a fourth team member without a Sprite of its own. It is an optional step on the Coordinator that reads the finished report aloud through Deepgram. Its work is recorded as its own task, and if it fails the job continues without audio.

## Layout

| Path | Contents |
|---|---|
| `app/coordinator/` | `pipeline.py` (workflow), `dispatch.py` (calls workers), `api.py`, `auth.py`, `preferences.py`, `report.py` |
| `app/workers/` | `researcher.py`, `editor.py`, `server.py` (the private worker API) |
| `app/approvals/service.py` | The only code that runs external writes |
| `app/connectors/` | Gateway client, registry, one adapter per partner, `demo.py` |
| `app/grounding.py` | Quote, figure, length and advice checks, in plain code |
| `config/`, `prompts/` | Models, limits, connectors, agent roles and instructions |
| `frontend/` | Next.js, TypeScript and Tailwind, exported as static files that the Coordinator serves |

## Job states

`PENDING → RUNNING → AWAITING_APPROVAL → APPROVED → COMPLETED`, or `FAILED` / `CANCELLED` (cancelled, rejected or expired). `APPROVED` with a failed action means delivery is still waiting and can be retried.

## Worker protocol

`POST /tasks` with `{task_id, attempt, job_id, kind, objective, payload}` returns `202` and a key; the Coordinator polls `GET /tasks/{key}`. The same attempt sent twice runs once. Polling keeps the worker Sprite awake; when it stops, the worker sleeps. A job has bounded attempts and a time limit per attempt.

## Why jobs are not lost or repeated

- Every step is stored before and after it runs. After a restart the Coordinator resumes and skips finished steps.
- Each approved action is claimed atomically, so two clicks or a restart cannot send it twice.
- Pinecone IDs are derived from content. Box uploads never overwrite: an identical file is recognised, a different one gets a new name.
- The briefing has one key per date, so a second trigger returns the same job.

## Adding a partner

Write an adapter in `app/connectors/` with `check()`, plus `propose()` and `execute()` if it writes. Add it to `config/connectors.yaml`. The Coordinator needs no change: the registry collects proposals and they join the same approval.
