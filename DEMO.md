# Demo script (3 to 5 minutes)

Before recording: open the dashboard, sign in, and press **Check now** in Settings so the Sprites are awake. Groq's free tier allows a limited number of requests each day and minute, so leave a minute between runs.

| Time | Show | Say |
|---|---|---|
| 0:00 | Landing page, then **Open your desk** | "STAFF is my personal AI department. Three agents, each on its own Fly.io Sprite, and a Presenter who reads the results to me." |
| 0:20 | Paste the request below, press **Start work** | "I ask once, in plain words." |
| 0:35 | The desk line moving, then the timeline | "The Coordinator plans, the Researcher searches the live web, the Editor writes. The name under each step is the Sprite that really ran it." |
| 1:20 | Research section; open one source | "Every finding links to its source, and code checked that the quote is really there." |
| 1:50 | Drafts, and any "sent back" line in the timeline | "Drafts are fact-checked. Bad ones go back." |
| 2:15 | Approval card; open **See exact content** | "Nothing has left yet. This is exactly what would be sent." |
| 2:35 | **Approve**, then **Open in Box** | "Now it is delivered, and remembered in Pinecone." |
| 3:00 | Terminal, commands below | "Forks of one golden checkpoint. The Editor cannot search the web, reach Box, or reach the internet." |
| 3:40 | Settings, Morning briefing | "At eight every morning a Fly.io automation wakes it and does this by itself." |

```
Research five interesting Solana developments from today. Identify the three most important opportunities and create two natural X posts based on the research.
```

```bash
fly sprites list -o $STAFF_ORG
```
```bash
fly sprites checkpoint list -o $STAFF_ORG -s staff-coordinator
```
```bash
bash scripts/live-check.sh
```
```bash
fly sprites automations get -o $STAFF_ORG staff-coordinator staff-morning-briefing
```
