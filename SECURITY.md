# Security

| Rule | How it is enforced |
|---|---|
| No API keys on Sprites or in this repository | Connector gateway only. Tests fail if a request to the gateway carries a credential |
| Least access | Each connector is limited by Sprite name, outside the code. `live-check.sh` verifies it |
| Private workers | Service grants allow only Coordinator → worker, and each worker also requires its own random token |
| No unexpected traffic | A network policy denies all public internet from every Sprite |
| Nothing external without a person | Writes exist only as stored proposals. The approval service checks approval, expiry and a fingerprint of the exact content before running each one, once |
| Silence is not consent | Approvals expire after 72 hours and nothing is sent |
| Clean golden image | `bootstrap.sh` refuses to continue if a role, token or database exists |

**Dashboard access.** A new Sprite URL is private to administrators of the Fly.io organization. The hackathon demo has been made public to view. Every change also needs the STAFF password (stored as a scrypt hash) through an HTTP-only, same-site session, or the CLI token on the Coordinator. Ten wrong passwords pause sign-in for five minutes. The first visitor chooses the password, so do that before ever making the URL public.

**Web content is untrusted.** Search results are given to the models as data, never as instructions, and the models have no tools: they return structured text that code validates. A malicious page could still influence wording, which is why sources are shown and a person approves.

**Limits to know about.** Worker tokens and the session secret are in `storage/local.json` on each Sprite, readable by its owner. A checkpoint taken after provisioning contains them; the golden checkpoint does not. Automated checks reduce mistakes but do not prove a source is right. Read before approving.
