# Band AI and GovernMind

The [Band worker](../app/band_agent.py) answers questions about the synthetic review queue in a room with only the agent and its owner. Band delivers the request and reply over a live connection. GovernMind retrieves the evidence from Hindsight and asks Groq for recommendations. The web application handles all approvals.

## Verified on 17 December 2026

During setup for the repository owner, Band Desktop was installed on Windows and the Python SDK connected a private remote agent. In a Band web room with one user and the GovernMind agent, the owner account sent `@GovernMind compare GOV-301`. The agent replied with these results.

| Field | Observed result |
| --- | --- |
| Policy | POL-PCI-02 |
| Without memory | Deny access · openai/gpt-oss-120b |
| With memory | Aggregate only · openai/gpt-oss-120b |
| Hindsight tickets matched to the ledger | GOV-221, GOV-183, GOV-156 |
| Final authority | Steward review required |

This is a transcription of the live check. The original room remains private. The [automated tests](../tests/test_governmind.py) also cover unexpected senders, extra participants, changes in membership during inference, malformed commands and attempted writes.

## Run the agent

1. Follow the [project setup](../README.md) and configure [Hindsight and Groq](HINDSIGHT_USAGE.md). Run the web app and worker from the same repository root so they share a ledger.
2. In [Band](https://app.band.ai/), open **Agents → Connect remote agent**. Create a private agent with directory listing off. Copy its agent ID and agent API key into `BAND_AGENT_ID` and `BAND_API_KEY` in the local `.env`. No local coding runtime or personal registry access is needed.
3. From an activated virtual environment, run `python -m app.band_agent` in a second terminal. The Windows launcher starts this worker for you when both Band values exist. Run just one worker for this agent. Its connection lasts while the process runs.
4. Open the agent in Band and choose **Create room**. Keep this room private. Select GovernMind from the mention picker and enter `queue`, `GOV-301` or `compare GOV-301`. A saved ticket returns its recorded outcome.

The worker verifies the account owner against the [Band profile](https://docs.band.ai/security/authentication) and checks the current participants before lookup and again before sending. It accepts fixed commands and known ticket IDs. The chat text never goes into the Groq prompt. Replies omit steward notes, credentials and raw model rationale. Limit use to synthetic examples. An owner can still share room history later.

Run `python -m app.verify_live` after syncing all examples to check the private agent identity and both provider connections. It consumes quota and does not send a Band message. The private room comparison above exercises message delivery separately.
