# Build status

Updated: 2026-12-26

## Working and verified live on Fly.io

| What | Evidence |
|---|---|
| Golden checkpoint and two forks | `staff-coordinator` checkpoint `v1`; `staff-researcher` and `staff-editor` forked from it |
| Full workflow across three Sprites | Demo request run several times; each task records the Sprite that ran it |
| Live research | 5 sourced findings per recent run, through Tavily |
| Morning automation | Triggered through Fly.io, exit code 0, produced a briefing. Next scheduled run 08:00 Africa/Lagos daily. An unattended scheduled run has not happened yet |
| Changing the schedule from the app | Time, pause and resume tested live; time zone kept |
| Isolation | `scripts/live-check.sh`: 9 of 9 passed |
| Connector health | Groq, Tavily, Pinecone, Box connected. Pinecone index created |
| Rejecting a delivery | Tested live; nothing was sent |
| Repeat provisioning | `provision.sh` run twice in a row successfully |

## Tests

- Automated: 54 passed (simulated gateway, real workers and Coordinator).
- Dashboard click-through in demo mode: passed (`tests/dashboard.e2e.js`).

## Not verified yet

- **Saving to Box and Pinecone live.** Built and tested against a simulated gateway, but no real write has happened, because it needs the owner's approval. Recalling memories in a live job depends on this too.
- Opening the dashboard through its public address in a browser. It was tested from inside the Sprite and locally.
- Deepgram audio: adapter only, no connector, never run live.
- A rebuild from nothing with the final code. The three scripts each succeeded, but the golden checkpoint holds the first version of the code; `deploy.sh` brought the Sprites up to date.

## Known limits

- Groq's free tier limits requests per day and per minute. Leave about a minute between jobs.
- The fact-check is strict and sometimes flags harmless wording. Flags are shown; the person decides.

## Next action

Open the dashboard, choose a password, review the waiting delivery and approve it. Then check the files in Box.
