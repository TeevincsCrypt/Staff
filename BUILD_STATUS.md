# Build status

Updated: 2026-12-28

## Working and verified live on Fly.io

| What | Evidence |
|---|---|
| Golden checkpoint and two forks | `staff-coordinator` checkpoint `v1`; `staff-researcher` and `staff-editor` forked from it |
| Full workflow across three Sprites | Demo request run several times; each task records the Sprite that ran it |
| Live research | 5 sourced findings per recent run, through Tavily |
| Morning automation | Triggered through Fly.io, exit code 0, produced a briefing. On December 27 it ran unattended at 08:00 Africa/Lagos, recalled 1 stored memory, and asked for approval 92 seconds later |
| Changing the schedule from the app | Time, pause and resume tested live; time zone kept |
| Isolation | `scripts/live-check.sh`: 9 of 9 passed |
| Connector health | Groq, Tavily, Pinecone, Box connected. Pinecone index created |
| Approving a delivery | The owner approved a real job from the dashboard on December 27: 6 memories saved to Pinecone and 2 files to Box |
| Landing page and dashboard | Served by the Coordinator at `/` and `/today/`. Checked in light, dark and phone sizes with real data |
| Front door | https://teevincs-staff.fly.dev forwards to the Coordinator; opened in a real browser, visitors can start limited jobs, owner-only changes without the password refused |
| Deepgram speech | A real report was read aloud on the Coordinator (2 min 3 s MP3) and transcribed back to check the words. The player works on desktop and phone sizes. On December 27 the owner ran a job that recorded audio, approved it, and the MP3 was saved to Box. The Presenter's own task is recorded, first in the December 27 morning briefing |
| Rejecting a delivery | Tested live; nothing was sent |
| Repeat provisioning | `provision.sh` run twice in a row successfully |

## Tests

- Automated: 62 passed (simulated gateway, real workers and Coordinator).
- Dashboard click-through in demo mode: passed (`tests/dashboard.e2e.js`).

## Not verified yet

- A rebuild from nothing with the final code. The three scripts each succeeded, but the golden checkpoint holds the first version of the code; `deploy.sh` brought the Sprites up to date.

## Known limits

- Groq's free tier limits requests per day and per minute. Leave about a minute between jobs.
- The fact-check is strict and sometimes flags harmless wording. Flags are shown; the person decides.

## Next action

Record the video with DEMO.md, then post and submit. The site has been public to view since December 27; visitors without the password were refused on all 8 change requests tested. Since December 31 a visitor can run up to 5 jobs a day: tested live with a real job (18 seconds, delivery simulated), while owner-only requests were still refused.
