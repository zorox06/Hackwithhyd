"""Private Band companion. Run one worker per agent with python -m app.band_agent."""

import asyncio
import logging
import os

import httpx
from band import Agent
from band.core.simple_adapter import SimpleAdapter
from band.runtime.formatters import strip_leading_mentions

from . import memory
from .engine import ITEMS, propose

HELP = "Try queue, GOV-301 or compare GOV-301. Only the GovernMind review queue can save decisions."


def answer(content):
    command = strip_leading_mentions(content).strip().upper().split()
    if command == ["QUEUE"]:
        done = {r["id"] for r in memory.ledger()}
        pending = [ticket for ticket in ITEMS if ticket not in done]
        return f"{len(pending)} of {len(ITEMS)} pending. " + (
            f"Try compare {pending[0]}." if pending else "All cases reviewed."
        )
    compare = len(command) == 2 and command[0] == "COMPARE"
    if (not compare and len(command) != 1) or command[-1] not in ITEMS:
        return HELP
    ticket = command[-1]
    item = ITEMS[ticket]
    rows = memory.ledger()
    saved = next((r for r in rows if r["id"] == ticket), None)
    if saved:
        return f"{ticket} · {item['policy']} · Reviewed · {saved['outcome']}"
    matches, source = memory.recall(item, rows)
    proposal = propose(item, matches, live=True)
    citations = ", ".join(r["id"] for r in proposal["memory_citations"]) or "none"
    lines = [f"{ticket} · {item['policy']}"]
    if compare:
        baseline = propose(item, [], live=True)
        lines.append(
            f"Without memory — {baseline['recommendation']} ({baseline['source']})"
        )
    lines.extend(
        [
            f"With memory — {proposal['recommendation']} ({proposal['source']})",
            f"Prior tickets — {citations} ({source})",
            "Steward review required.",
        ]
    )
    return "\n".join(lines)


class ReviewAdapter(SimpleAdapter):
    def __init__(self, owner, agent_id, replied=None):
        self.replied = replied
        super().__init__()
        self.owner = owner
        self.agent_id = agent_id

    async def on_message(
        self, msg, tools, history, participants_msg, contacts_msg, **kwargs
    ):
        if msg.sender_type != "User" or msg.sender_id != self.owner:
            return
        expected = {self.owner, self.agent_id}

        async def private():
            return {p.id for p in await tools.get_participants()} == expected

        if not await private():
            return
        # The synchronous SDK creates its own event loop in the worker thread.
        reply = await asyncio.to_thread(answer, msg.content)
        if await private():
            await tools.send_message(content=reply, mentions=[self.owner])
            if self.replied is not None:
                self.replied.set()


async def connect(replied=None):
    key, agent_id = os.environ["BAND_API_KEY"], os.environ["BAND_AGENT_ID"]
    async with httpx.AsyncClient(timeout=15) as client:
        response = await client.get(
            "https://app.band.ai/api/v1/agent/me", headers={"X-API-Key": key}
        )
        response.raise_for_status()
        profile = response.json()["data"]
    if (
        not profile.get("owner_uuid")
        or profile["id"] != agent_id
        or profile.get("listed_in_directory") is not False
    ):
        raise ValueError("Expected the configured private Band agent.")
    return Agent.create(
        adapter=ReviewAdapter(profile["owner_uuid"], agent_id, replied),
        agent_id=agent_id,
        api_key=key,
    )


async def wake_once():
    # An offline mention is queued by Band. The SDK authenticates and drains it.
    replied = asyncio.Event()
    try:
        async with asyncio.timeout(100):
            agent = await connect(replied)
            async with agent:
                try:
                    await asyncio.wait_for(replied.wait(), timeout=65)
                    await asyncio.sleep(1)  # let the SDK acknowledge delivery
                except TimeoutError:
                    pass
        return {"replied": replied.is_set()}
    except Exception as exc:  # noqa: BLE001 - never log a websocket URL or API key
        from fastapi import HTTPException

        raise HTTPException(503, type(exc).__name__) from None


async def run():
    agent = await connect()
    async with agent:
        if not agent.is_running:
            raise RuntimeError("Agent did not start.")
        print(
            "GovernMind is connected to Band. Waiting for owner commands.", flush=True
        )
        await agent.run_forever()


if __name__ == "__main__":
    # Never log websocket URLs, room contents or credentials.
    logging.disable(logging.CRITICAL)
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        pass
    except Exception as exc:  # noqa: BLE001 - keep SDK errors containing secrets out of logs
        raise SystemExit(
            f"Band connection failed ({type(exc).__name__}). Check private agent settings and connectivity."
        ) from None
