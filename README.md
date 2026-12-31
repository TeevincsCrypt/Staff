# STAFF

**Your personal AI department.** Give it one job. A small team of AI agents researches it, writes it up and checks it, and nothing is saved anywhere else until you say yes.

**[Try it live, no password needed](https://teevincs-staff.fly.dev/today/)** · Built for [Fly.io Hack-mas 2026](https://fly.io/hackmas)

![The STAFF landing page, with ID badges for the Coordinator, Researcher, Editor and Presenter](docs/images/landing.png)

## What you can ask for

> Research five interesting Solana developments from today. Identify the three most important opportunities and create two natural X posts based on the research.

You get back a research report with sources, drafts ready to post and, if you like, a recording of the report read aloud. You can also have a briefing prepared every morning, before you ask.

## Meet the team

| Who | What they do | Where they work |
|---|---|---|
| **Coordinator** | Plans the job, hands out the work and asks for your approval | Its own Sprite |
| **Researcher** | Searches the live web and fact-checks the Editor | Its own Sprite |
| **Editor** | Writes posts, threads and briefs in your style | Its own Sprite |
| **Presenter** (optional) | Reads the finished report aloud | The Coordinator's Sprite |

A [Sprite](https://fly.io/sprites) is a small cloud computer from Fly.io that sleeps when it has nothing to do.

## How a job works

```mermaid
flowchart LR
    You([You ask]) --> C[Coordinator<br/>plans]
    C --> R[Researcher<br/>finds sources]
    R --> E[Editor<br/>writes]
    E --> F[Researcher<br/>fact-checks]
    F -- needs changes --> E
    F --> P[Presenter<br/>records]
    P --> A{You approve?}
    A -- yes --> D[(Box files and<br/>Pinecone memory)]
    A -- no --> N[Nothing is sent]
```

1. **Plan.** The Coordinator breaks up your request and looks for related memories from past jobs.
2. **Research.** Every finding needs a source. Quotes are looked up in the source text, and a finding with a figure its source does not contain is dropped.
3. **Write.** The Editor uses only those findings.
4. **Fact-check.** The Researcher checks the drafts with a different AI model. Weak drafts go back for changes, up to twice. Anything still doubtful is marked for you.
5. **Approve.** You see the exact files and memories first. If you reject them, or don't answer within 72 hours, nothing is sent.

![The approval page, listing each file and memory that is waiting for a decision](docs/images/approval.png)

STAFF never posts for you. It hands you the draft, and you decide what to do with it.

## Try it on your computer

You need Python 3.11+ and Node 20.9+. No accounts or keys.

```bash
git clone https://github.com/TeevincsCrypt/Staff.git
```

```bash
cd Staff && bash scripts/demo.sh
```

Open http://localhost:8080 and choose any password. This is **demo mode**: it uses sample data, says so on every page, and sends nothing.

## Run your own

STAFF fits the Fly.io Free plan's limit of three Sprites, though usage still counts against your credit.

1. Add your services in the Fly.io dashboard: [CONNECTORS.md](CONNECTORS.md)
2. Run the setup scripts: [DEPLOYMENT.md](DEPLOYMENT.md)

## Built on Sprites

| Sprites feature | How STAFF uses it |
|---|---|
| Checkpoints and forks | One clean "golden" checkpoint. The Researcher and the Editor are forks of it |
| Service grants | Only the Coordinator can call the others. The Editor cannot reach the Researcher |
| Connector gateway | Reaches every outside service, so no API key is ever stored on a Sprite |
| Connector access rules | Only the Researcher can search the web. Only the Coordinator can save anything |
| Network policy | Every Sprite is blocked from the open internet |
| Automations | Wakes the Coordinator for the morning briefing, at 8:00 AM Lagos time unless you change it |
| Sleep and saved disk | Work is kept while the Sprites sleep |

**Connected services:** Groq (AI models), Tavily (web search), Pinecone (memory), Box (files) and Deepgram (voice, optional).

**Made with:** Python, FastAPI and SQLite, with a Next.js, TypeScript and Tailwind CSS dashboard.

<details>
<summary><strong>Command line</strong></summary>

You can also run jobs and decide on approvals from the Coordinator's command line:

```bash
fly sprites exec -o YOUR_ORG -s staff-coordinator -- staff jobs
```

| Command | What it does |
|---|---|
| `staff run "..."` | Start a job and follow it |
| `staff jobs` | List jobs |
| `staff job ID` | Follow one job |
| `staff agents` | Show the team |
| `staff approvals` | Show what needs a decision |
| `staff approve ID` / `staff reject ID` | Decide |
| `staff connectors` | Test every connected service |
| `staff daily-brief` | Run today's briefing now |
| `staff schedule` | Show the morning schedule |

</details>

<details>
<summary><strong>Tests</strong></summary>

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt && .venv/bin/python -m pytest
```

These run against a simulated gateway, so they need no accounts. `scripts/live-check.sh` runs read-only checks against real Sprites.

</details>

## Learn more

| Document | What's inside |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | How the parts fit together |
| [SECURITY.md](SECURITY.md) | How keys, access and approvals are protected |
| [CONNECTORS.md](CONNECTORS.md) | Setting up each service |
| [DEPLOYMENT.md](DEPLOYMENT.md) | Putting it on Fly.io |
| [BUILD_STATUS.md](BUILD_STATUS.md) | What has been proven live, and what hasn't |
| [DEMO.md](DEMO.md) | The demo video script |
