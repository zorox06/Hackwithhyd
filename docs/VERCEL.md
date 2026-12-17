# Hosting GovernMind on Vercel

## Production verification

On 17 December 2026 the [Hobby deployment](https://governmind.vercel.app) returned 60 pending cases and 12 examples for a new browser. GOV-301 showed Groq's GPT-OSS 120B with three Hindsight citations. A synthetic approval persisted across requests, appeared as evidence for GOV-313 and was included in a Hindsight audit reflection. A second session retained its original 12 examples. An attempt to submit the first session's proposal in the second returned HTTP 409.

With the local Band worker stopped, the private agent answered `compare GOV-303` in four seconds. Groq classified the field as personal without memory and non-personal after retrieving GOV-208 from Hindsight. No other user was in the room. The [hosted tests](../tests/test_cloud.py) check isolation and rejection of invalid webhook URLs with simulated providers.

## Architecture

The [project configuration](../vercel.json) builds the Next.js export in `web/out`. Vercel rewrites API paths to [one Python function](../api/index.py). Each request gets its own context. No writable deployment filesystem or resident process is needed.

## First deployment

1. In Hindsight, create a dedicated empty bank for the public demo. Seed it from the local app with a new SQLite filename and the public bank ID. Use **Memory → Sync to Hindsight** and confirm that all 12 examples were retained. Keep this bank separate from local or private reviews.
2. Import the repository root on the Vercel Hobby plan. Select **Other** as the preset. Keep the root directory at `./`. The committed configuration supplies the build and output settings.
3. Add the Groq, Hindsight and Band variables from [the template](../.env.example) as sensitive **Production** settings. Set the hosted bank name and omit `GOVERNMIND_DB`. Add two independent, random 32-byte hex secrets named `SESSION_SIGNING_KEY` and `BAND_WAKE_SECRET`. Keep them out of source control. Deploy.
4. Check `/health` for configuration, then open GOV-301 to check real responses. Look for a Groq model and all three Hindsight citations. Approve it in a test browser and check that GOV-313 can cite it. A separate browser profile should still have 60 pending requests.

## Band wake-up

Configure the private remote agent with [Band's wake-up API](https://docs.band.ai/api/agent-api/agent-api-identity/update-agent-me). Use the production HTTPS origin followed by `/band/wake/` and the lowercase SHA-256 hex digest of `BAND_WAKE_SECRET`. Set the webhook secret to the original value. Treat the full URL as confidential. Avoid sending requests to a preview deployment.

Stop the local agent process before testing. In a private room with only the owner and agent, mention GovernMind and send `compare GOV-301`. Band can wake the function to drain queued messages through the authenticated SDK connection. The function ignores inbound webhook content. It checks the owner's identity and the room membership before sending a reply. The private agent uses the shared examples and has no access to another visitor's browser session. It can appear offline between mentions.

## What persists

The browser receives a signed, secure, HTTP-only cookie that expires after seven days. Clearing the cookie starts another demo. It does not erase records in Hindsight. The provider stores demo reasons and decisions with opaque workspace tags. For synthetic use only. Never submit real personal data, credentials or confidential review notes.

The function checks the signed proposal, ticket, session, one-hour expiry and ledger size before accepting a review. A failed cloud write asks the visitor to retry. The public demo does not implement transactional locking between simultaneous writers. Use one reviewer per session. Rate limiting applies per warm function and provider quotas still apply. Rotate the signing key to invalidate sessions, and rotate the Band wake URL and secret together if disclosed.
