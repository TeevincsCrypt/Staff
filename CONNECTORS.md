# Connectors

STAFF calls `http://sprite.internal/v1/gateway/...`. Fly.io adds the credentials outside the Sprite. The code finds connections by asking the gateway, so no connection ID is stored here.

| Partner | Used for | Fly.io connector type | Allowed Sprite name prefix |
|---|---|---|---|
| Groq | Language models | Custom API (`https://api.groq.com/openai/v1`) | `staff-` |
| Tavily | Live web search | Tavily | `staff-researcher` |
| Pinecone | Embeddings and memory | Pinecone | `staff-coordinator` |
| Box | Saved files | Box | `staff-coordinator` |
| Deepgram (optional) | Spoken briefing | Deepgram | `staff-coordinator` |

## Set one up

1. Create the account and an API key at the partner (Box uses a sign-in instead).
2. In the Fly.io dashboard, open your organization, then **Connectors**, and add it.
3. Paste the key **there only**, and set the Sprite name prefix from the table.
4. Run `staff connectors` on the Coordinator, or press **Check now** in Settings.

## Details

- **Groq**: models are listed in `config/staff.yaml` in order of preference; a rate-limited model falls through to the next. Drafts are fact-checked by a different model from the one that wrote them.
- **Pinecone**: index `staff-memory` (serverless, 1,024 dimensions, `llama-text-embed-v2`), created by `staff setup-memory`. Namespaces `research` and `writing`. Metadata: `job_id`, `source`, `created_at`, `category`, `confidence`. If it is down, the job says so and continues.
- **Box**: `STAFF/Research/{Daily,Projects}`, `STAFF/Content/Approved`, `STAFF/Audio/Briefings`, created when first needed. If it is down, files stay on the Coordinator and delivery can be retried.
- **Deepgram**: reads the report aloud as an MP3 when "Read reports aloud" is on in Settings (off by default). At most three requests of 1,900 characters per report, billed to your Deepgram account. Speech was tested live on December 27. If it fails, the job carries on without audio.
