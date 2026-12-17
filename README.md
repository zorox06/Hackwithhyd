# GovernMind

**[Open the live review queue](https://governmind.vercel.app)** · Synthetic examples only. Decisions are specific to your browser session.

A data steward at the fictional Nimbus Health & Pay has 60 cases to review. GovernMind compares a policy-only recommendation with one informed by earlier decisions. The steward can check the evidence, approve the proposal, change it or reject it. The next related case can cite that decision.

**Try GOV-301.** Growth wants raw card numbers for churn reporting. The policy alone leads to a denial. Three prior tickets establish a narrower option, weekly aggregates with a 90-day review. Open **Compare memory** to see both answers.

[Watch the narrated walkthrough](content/governmind.mp4) · [Read the technical article](article.md) · [Browse the publication kit](content/README.md)

![GovernMind review queue](content/images/queue.png)

## Run locally

Use Python 3.12 and Node.js 24 with npm. From the repository root, run the following commands in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm --prefix web ci
npm --prefix web run build
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

On macOS or Linux use `python3` to create the environment and replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`. Open [the review queue](http://127.0.0.1:8000/) or [interactive API docs](http://127.0.0.1:8000/docs). FastAPI serves the Next.js static export. Rebuild and restart after changing the frontend.

The default demo uses SQLite and deterministic rules. No keys are required. For hosted inference or memory, copy `.env.example` to `.env`, set the relevant values and restart. Use a dedicated synthetic bank. Follow the [Hindsight setup and verification guide](docs/HINDSIGHT_USAGE.md) to sync the example tickets and check recall. API usage may incur charges.

## Live integrations

On Windows, after installing dependencies and building the frontend, launch [Start-GovernMind.cmd](Start-GovernMind.cmd) in place of the final command above. It starts the local server and, when configured, a separate private Band worker. Keep both windows open while using the demo. On other platforms, run `python -m app.band_agent` beside the web server.

| Service | What to try |
| --- | --- |
| [Hindsight Cloud](docs/HINDSIGHT_USAGE.md) | Sync the 12 examples and inspect the three prior decisions behind GOV-301. |
| [Groq](app/llm.py) | Compare GOV-301 with memory on and off. Check the source for the actual responding model. |
| [Band AI](docs/BAND_AI_USAGE.md) | Mention the private agent in a room with just its owner and send `compare GOV-301`. |

After syncing, run `python -m app.verify_live` from the activated environment. This checks scoped recall, both Groq models and Band identity. It uses provider quota. The [live run notes](docs/BAND_AI_USAGE.md) show the end-to-end result. Local credentials, SQLite files and the virtual environment stay outside version control.

## Vercel deployment

[Vercel setup](docs/VERCEL.md) covers the static export, Python API, private Band webhook, and isolated demo data. The public build uses a separate Hindsight bank and signed browser sessions. Use synthetic information only.

## One-minute walkthrough

1. Open **Start review** on a fresh queue. Compare GOV-301 with memory off and on. Expand GOV-221 to read the evidence.
2. Approve the aggregate recommendation. Search for GOV-313 to see GOV-301 among its precedents. **Approve** accepts the displayed recommendation, including when it says to deny access.
3. Open **Demo guide** and select GOV-303 to see how a campaign code differs from a customer identifier. Try GOV-308 to resolve conflicting precedents. **Edit** records a replacement decision. **Reject** rejects the proposal and flags similar cases for review.
4. Look up a ticket in **Memory**. Open **Audit log** for the exportable record of your own decisions. **Insights** shows the isolated replay.

To rehearse again, choose a new file with `GOVERNMIND_DB` and restart. If using Hindsight, choose a fresh bank as well. No real systems are changed.

## How it works

```mermaid
flowchart LR
    A[Steward queue] --> B[FastAPI]
    B --> C[Policy checks]
    C --> D[Scoped precedents]
    D --> E[Recommendation]
    E --> A
    A -->|Human decision| F[(SQLite ledger)]
    F --> D
    F -. Retain .-> H[Hindsight]
    H -. Recall IDs .-> D
    H -. Reflect .-> G[Audit brief]
    F --> G
    E -. Optional refinement .-> I[Groq]
```


- **Data** — [The generator](scripts/generate.py) builds 60 table schemas, 600 columns, six internal demo policies and 60 ordered cases. The four themes cover 15 classifications, 20 access requests, 15 violations and 10 exceptions. The ground truth file is used only for scoring.
- **Queue** — [FastAPI](app/main.py) prioritizes risk within each incoming batch of 12. Queue confidence is a local heuristic, not a calibrated probability. Opening a case runs both comparison paths. When configured, Groq may refine the detail view within the allowed outcomes.
- **Decisions** — [The engine](app/engine.py) checks case metadata, expiry and applicable precedents. SQLite commits the steward's decision before syncing it to Hindsight. A version check prevents a stale review from overwriting a newer decision. One process and one steward are supported.
- **Failure handling** — Conflicting or rejected precedents require resolution. Missing purpose prompts a question. Expired exceptions lose authority. Repeated submissions are refused. The [Groq adapter](app/llm.py) validates tool output, requests repairs, backs off on rate limits and tries the backup model before showing a manual-review fallback. Remote memory failures use the local ledger.
- **Privacy boundary** — Synthetic metadata only. Pattern checks block common personal identifiers, credentials and some instruction-like input. Free text can still contain sensitive data that patterns miss. Never enter real personal data or secrets. No authentication, tenant isolation or production connector is included. Run on localhost.

## Tests and measurements

After activating the virtual environment, run these from the root.

```sh
python -m pytest -q
python -m app GOV-301
python scripts/generate.py
python -m app.evaluate
npm --prefix web run check
```

The [benchmark report](docs/EVAL_RESULTS.md) includes mistakes, metric definitions and the rolling chart. The local replay agreed with **36 of 60** labels without memory and **55 of 60** with prior feedback. Pairwise consistency declined from 100% to 80.2%. Repeated synthetic patterns favor this kind of retrieval. The results do not measure live Groq or hosted Hindsight performance.

![Decision agreement over the last ten reviews](docs/learning.png)

## Repository guide

| Location | Purpose |
| --- | --- |
| [web/app](web/app) | Responsive Next.js and TypeScript interface |
| [app](app) | FastAPI, policy rules, memory adapters and replay |
| [data](data) and [policies](policies) | Generated demo fixtures and policy definitions |
| [tests](tests) | API integration tests and simulated provider failures |
| [Band AI walkthrough](docs/BAND_AI_USAGE.md) | Private room setup, access checks and verified comparison |
