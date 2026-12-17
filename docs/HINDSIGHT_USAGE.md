# Hindsight integration

GovernMind keeps an inspectable SQLite ledger and optionally connects to a dedicated Hindsight bank using the Python SDK. All tickets belong to one synthetic organization. Keep each ledger paired with one bank.

## Enable and verify

1. Copy `.env.example` to `.env`. Set `HINDSIGHT_API_URL` to the base URL shown by your Hindsight service, `HINDSIGHT_API_KEY` when required and `HINDSIGHT_BANK` to a dedicated demo bank. The default bank name is `org-governance`. Do not use a production bank.
2. Restart the server and open **Memory → Sync to Hindsight**. This explicitly sends the 12 examples and any outstanding decisions. Wait for indexing before trying the comparison. Each new decision also triggers delivery.
3. Open GOV-301 and expand its prior decisions. Confirm the status indicates Hindsight and look for matching document IDs including GOV-221. Approve the proposal. Check GOV-301 in your Hindsight bank and revisit GOV-313 after indexing.
4. Open **Audit log** to request a short reflection. Check any generated narrative against the listed tickets. The local record is the source of truth for the export.

## What crosses the boundary

For [Hindsight Cloud](https://docs.hindsight.ai/cloud/api-integration/), use `https://api.hindsight.ai` and the API key from your account. Each retain, recall or reflection uses its own SDK session. This lets concurrent worker threads close their own HTTP connections safely.

[Retention](https://hindsight.ai/oss/developer/api/retain) uses one stable document ID per ticket. The content summarizes the asset, column, policy, outcome and reason. Metadata and tags include the steward alias, ticket, outcome and any expiry. The scope tag is a hash of the domain, case type, field, policy and request description. Exceptions use the exact asset. Only synthetic data belongs in this demo.

[Recall](https://hindsight.ai/oss/developer/api/recall) queries the case description with strict scope tags. GovernMind intersects returned document IDs with local evidence. Unsent decisions remain usable locally. Foreign IDs and unsupported outcomes cannot grant permissions. An acknowledged resolution supersedes older conflicting decisions. The inspector searches the local ledger, including cached and pending records.

[Reflection](https://hindsight.ai/oss/developer/api/reflect) is requested for the reviewed tickets when opening the audit log. A failure leaves a local summary. This operation is advisory.

When the service is unavailable, the UI reports the fallback. Use **Sync to Hindsight** again after recovery. The demo stores a per-ticket delivery flag. Changing banks requires a separate database. Do not reuse ticket IDs across unrelated datasets in the same bank.

## Groq

Set `GROQ_API_KEY` independently. Model IDs are configurable in the environment. Opening a pending case can invoke the provider twice, once for each comparison. [Tool calling](https://console.groq.com/docs/tool-use/overview) is restricted to a single recommendation schema. The app supplies the policies and precedents and validates outcomes before they reach the interface. The model has no write tools.

## Evaluation boundary

On 17 December 2026, the live checks returned all 12 seeded ticket IDs across the eight example scopes. Groq responded with both `openai/gpt-oss-120b` and `openai/gpt-oss-20b`. A separate verification bank accepted a synthetic approval of GOV-301. The application retrieved it for GOV-313 and the audit endpoint returned a Hindsight reflection referencing GOV-301. That test kept the main demo ledger at 60 pending cases.

The bundled replay always uses a fresh in-process memory list. It never reads or writes the configured bank. The test suite uses simulated cloud responses, including outages and untrusted IDs. Live provider behavior requires separate verification with credentials.
