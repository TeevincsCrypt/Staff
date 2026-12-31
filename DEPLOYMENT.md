# Deployment

You need a Fly.io account with Sprites, [flyctl](https://fly.io/docs/flyctl/install/) 0.5.34+, Python 3.11+ and Node 20.9+. Everything fits the Free plan's limit of 3 Sprites. Usage still counts against your plan's credit; check it with `fly billing usage -o YOUR_ORG`.

First add the connectors in [CONNECTORS.md](CONNECTORS.md). Then:

```bash
export STAFF_ORG=your-fly-org-slug
(cd frontend && npm ci && npm run build)
bash scripts/create-golden.sh          # template Sprite + clean golden checkpoint
bash scripts/fork-workers.sh v1        # use the checkpoint ID printed by the step above
bash scripts/provision.sh              # roles, services, grants, firewall, schedule, Pinecone index
bash scripts/live-check.sh             # read-only proof that isolation and connectors work
```

The landing page is at `/` and the dashboard at `/today/`. Open the URL that `provision.sh` prints, sign in to Fly.io and choose your STAFF password.

On the Free plan `staff-coordinator` doubles as the template, so the golden checkpoint is taken **before** it gets a role, tokens or a schedule. With room for a fourth Sprite, `export GOLDEN=staff-golden` first.

| Later | Command |
|---|---|
| Update the code | `bash scripts/deploy.sh` (after `npm run build`) |
| Run the briefing now | `bash scripts/daily-brief.sh` |
| Replace worker tokens | `bash scripts/provision.sh` again; data is kept |
| Forgotten password | `fly sprites exec -o $STAFF_ORG -s staff-coordinator --tty -- staff set-password` |
| Service logs | `fly sprites exec -o $STAFF_ORG -s staff-coordinator -- tail -50 /opt/staff/storage/logs/staff.jsonl` |

`deploy.sh` updates running Sprites, not old checkpoints. To refresh the golden checkpoint, build a new template with `create-golden.sh`.

## Showing it to judges

The URL is private by default. This covers the landing page too. To let anyone look around and run a few practice jobs, set your password first, then:

```bash
fly sprites config update -o $STAFF_ORG -s staff-coordinator --url-auth public
```

Everyone with the link can then read all of your own jobs, drafts and reports. They can also run up to 5 jobs a day each, which uses your Groq and Tavily allowance; change or turn this off under `guests` in `config/staff.yaml`. Visits also wake the Sprite, which uses credit. Set it back with `--url-auth sprite`.

## A nicer address (optional)

Fly.io's documentation shows no custom domains for Sprites, so `front-door/` is a small Fly.io app that forwards visitors to the Coordinator. It stores nothing. The Sprite URL must be public for it to work, and making the Sprite private closes this address too.

Change `app` in `front-door/fly.toml` and the address in `front-door/Caddyfile` to your own, then:

```bash
cd front-door && fly deploy --ha=false
```

To add a domain you own, run this and create the DNS records it prints:

```bash
fly certs add yourdomain.com -a YOUR_APP
```
