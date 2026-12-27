# Build status

Updated: 2026-12-27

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
| Approving a delivery | The owner approved a real job from the dashboard on December 27: 6 memories saved to Pinecone and 2 files to Box |
| Landing page and dashboard | Served by the Coordinator at `/` and `/today/`. Checked in light, dark and phone sizes with real data |
| Front door | https://teevincs-staff.fly.dev forwards to the Coordinator; opened in a real browser, changes without the password refused |
| Deepgram speech | A real report was read aloud on the Coordinator (2 min 3 s MP3) and transcribed back to check the words. The player works on desktop and phone sizes. On December 27 the owner ran a job that recorded audio, approved it, and the MP3 was saved to Box |
| Rejecting a delivery | Tested live; nothing was sent |
| Repeat provisioning | `provision.sh` run twice in a row successfully |

## Tests

- Automated: 58 passed (simulated gateway, real workers and Coordinator).
- Dashboard click-through in demo mode: passed (`tests/dashboard.e2e.js`).

## Not verified yet

- Recalling stored memories in a live job. The first memories were saved on December 27; no job has run since.
- The Presenter's own task record in a live job. The live audio job ran just before that was added.
- A rebuild from nothing with the final code. The three scripts each succeeded, but the golden checkpoint holds the first version of the code; `deploy.sh` brought the Sprites up to date.

## Known limits

- Groq's free tier limits requests per day and per minute. Leave about a minute between jobs.
- The fact-check is strict and sometimes flags harmless wording. Flags are shown; the person decides.

## Next action

Record the video with DEMO.md, then post and submit. The site has been public to view since December 27; visitors without the password were refused on all 8 change requests tested.
