# STAFF

**Your personal AI department.** STAFF is a personal agent that works like a small team. Give it one job in plain words. It researches the live web, writes the drafts and checks the facts. Nothing is saved to your accounts until you say yes.

### [Try it live, no password needed →](https://teevincs-staff.fly.dev/today/)

Built for [Fly.io Hack-mas 2026](https://fly.io/hackmas). Runs on three Fly.io Sprites and uses five connectors.

![The STAFF landing page, with ID badges for the Coordinator, Researcher, Editor and Presenter](docs/images/landing.png)

**On this page:** [What it does](#what-it-does) · [Try it](#try-it) · [Meet the team](#meet-the-team) · [How a job works](#how-a-job-works) · [Connected services](#connected-services) · [How it uses Sprites](#how-it-uses-sprites) · [Run your own](#run-your-own) · [For developers](#for-developers)

## What it does

You ask for something like this:

> Research five interesting Solana developments from today. Identify the three most important opportunities and create two natural X posts based on the research.

You get back:

- **A research report**, with a source for every finding
- **Drafts** in your writing style, ready to copy
- **A recording** of the report read aloud, if you turn that on

STAFF also remembers work you approved before, and prepares a briefing every morning without being asked.

It never posts for you. It hands you the draft, and you decide what to do with it.

## Try it

**On the live site.** Open [the live site](https://teevincs-staff.fly.dev/today/), type a question and press **Start work**.

| Visitors can | Only the owner can |
|---|---|
| Run 5 real jobs a day (20 a day for all visitors together) | Change settings and check services |
| Read the results, then approve or reject them | Make real deliveries to Box and Pinecone |
| Look around the owner's jobs and reports | Use saved memory and voice recordings |

A visitor's approval is practice: nothing is sent. Visitors cannot see each other's jobs, but the owner can see them all.

**On your computer.** You need Python 3.11+ and Node 20.9+, but no accounts or keys.

```bash
git clone https://github.com/TeevincsCrypt/Staff.git
```

```bash
cd Staff && bash scripts/demo.sh
```

Then open http://localhost:8080 and choose any password. This is **demo mode**. It uses sample data, says so on every page, and sends nothing.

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
2. **Research.** The Researcher searches the web. A finding needs a source, and it is dropped if it contains a figure the source does not. Quotes are looked up in the source text.
3. **Write.** The Editor uses only those findings.
4. **Fact-check.** The Researcher checks the drafts with a different AI model. Weak drafts go back for changes, up to twice. Anything still doubtful is marked for you.
5. **Record.** If voice is on, the Presenter reads the report aloud.
6. **Approve.** You see the exact files and memories first. If you reject them, or don't answer within 72 hours, nothing is sent.

![The approval page, listing each file and memory that is waiting for a decision](docs/images/approval.png)

The checks catch a lot, but not everything. Open the sources before you rely on something important.

## Connected services

| Service | What STAFF uses it for | Who can use it |
|---|---|---|
| **Groq** | The AI models that plan, write and check | All three Sprites |
| **Tavily** | Searching the live web | Researcher only |
| **Pinecone** | Remembering approved findings and drafts | Coordinator only |
| **Box** | Filing approved reports, drafts and recordings | Coordinator only |
| **Deepgram** (optional) | Reading reports aloud | Coordinator only |

STAFF reaches all of them through Fly.io's connector gateway, so **no service's API key is ever stored on a Sprite**.

## How it uses Sprites

| Sprites feature | What STAFF does with it |
|---|---|
| Checkpoints and forks | The Researcher and the Editor are copies of one clean "golden" checkpoint |
| Service grants | Only the Coordinator can call the others. The Editor cannot reach the Researcher |
| Connector gateway and rules | Each Sprite can use only the services in the table above |
| Network policy | Every Sprite is blocked from the open internet |
| Automations | Wakes the Coordinator for the morning briefing, at 8:00 AM Lagos time unless you change it |
| Sleep and saved disk | Work is kept while the Sprites sleep |

## Run your own

To have your own STAFF, with your own Box and memory, you need a Fly.io account and some comfort with the command line. It fits the Free plan's limit of three Sprites, though usage still counts against your credit.

1. Add your services in the Fly.io dashboard: [CONNECTORS.md](CONNECTORS.md)
2. Run the setup scripts: [DEPLOYMENT.md](DEPLOYMENT.md)

## For developers

**Made with:** Python, FastAPI and SQLite, with a Next.js, TypeScript and Tailwind CSS dashboard.

| Folder | What's inside |
|---|---|
| `app/` | The Coordinator, the workers, approvals and connectors |
| `frontend/` | The landing page and dashboard |
| `config/` and `prompts/` | Settings and each agent's instructions |
| `scripts/` | Setup, updates and checks |
| `front-door/` | The small app behind the public address |
| `tests/` | Automated tests |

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
