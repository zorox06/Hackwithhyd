"""Run with python -m uvicorn app.main:app from the project root."""

import hashlib
import json
import os
import sqlite3
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from . import cloud, evaluate, memory
from .engine import (
    ASK,
    CATALOG,
    ITEMS,
    POLICIES,
    RISK,
    ROOT,
    check,
    conditions_for,
    propose,
)

app = FastAPI(title="GovernMind")
# Single-process demo. Bind decisions to what the steward actually saw.
snapshots = {}


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["Approve", "Edit", "Reject"]
    version: str = Field(max_length=16000)
    outcome: str = ""
    reason: str = Field(default="", max_length=260)
    confirm: bool = False


def lookup(ticket):
    if ticket not in ITEMS:
        raise HTTPException(404, "Unknown ticket.")
    return ITEMS[ticket]


@app.get("/queue")
def queue():
    rows = memory.ledger()
    done = {r["id"]: r for r in rows}
    items = []
    for ticket, i in ITEMS.items():
        p = propose(i, rows)
        items.append(
            dict(
                **i,
                regulation=POLICIES[i["policy"]]["regulation"],
                confidence=p["confidence"],
                count=len(p["memory_citations"]),
                conflict=p["conflicts_with_precedent"],
                decision=done.get(ticket),
            )
        )
    return {
        "items": sorted(
            items,
            key=lambda i: ((int(i["id"][4:]) - 301) // 12, RISK.index(i["severity"])),
        ),
        "memories": len(rows),
        "cloud": bool(os.getenv("HINDSIGHT_API_URL")),
        "groq": bool(os.getenv("GROQ_API_KEY")),
    }


@app.get("/items/{ticket}")
def detail(ticket: str):
    i = lookup(ticket)
    rows = memory.ledger()
    decision = next((m for m in rows if m["id"] == ticket), None)
    matches, status = memory.recall(i, rows)
    on = propose(i, matches, live=not decision)
    off = propose(i, [], live=not decision)
    version = hashlib.sha256(
        json.dumps([ticket, len(rows), on], sort_keys=True).encode()
    ).hexdigest()
    if cloud.workspace.get():
        version = cloud.pack(ticket, len(rows), on)
    else:
        snapshots[ticket] = (version, len(rows), on)
    return {
        "item": i,
        "asset": CATALOG[i["asset"]],
        "policy": POLICIES[i["policy"]],
        "on": on,
        "off": off,
        "version": version,
        "status": status,
        "decision": decision,
    }


@app.post("/items/{ticket}/decision")
def decide(ticket: str, body: Decision):
    i = lookup(ticket)
    snapshot = (
        cloud.unpack(ticket, body.version)
        if cloud.workspace.get()
        else snapshots.get(ticket)
    )
    if not snapshot or snapshot[0] != body.version:
        raise HTTPException(409, "Reopen the case to see the latest recommendation.")
    _, size, p = snapshot
    action = body.action
    outcome = {
        "Approve": p["recommendation"],
        "Reject": "Rejected",
        "Edit": body.outcome,
    }.get(action)
    if action == "Edit" and outcome not in p["options"]:
        raise HTTPException(422, "Choose an available outcome.")
    if action != "Approve" and not body.reason.strip():
        raise HTTPException(422, "Add a reason for this decision.")
    conflict = p["conflicts_with_precedent"] or any(
        m["outcome"] != outcome for m in p["memory_citations"]
    )
    if conflict and not body.confirm:
        raise HTTPException(409, "Acknowledge the different precedent before saving.")
    if p["conflicts_with_precedent"] and (action == "Approve" or outcome == ASK):
        raise HTTPException(422, "Choose a resolution or reject the recommendation.")
    reason = body.reason.strip() or p["rationale"]
    row = memory.record(i, outcome, reason, action, p["memory_citations"], conflict)
    row["proposed"] = p["recommendation"]
    row["conditions"] = conditions_for(i, outcome)
    try:
        if cloud.workspace.get():
            rows = memory.ledger()
            if len(rows) != size or any(m["id"] == ticket for m in rows):
                raise HTTPException(409, "The queue changed. Reopen this case.")
            if memory.deliver(row) != "Hindsight":
                raise HTTPException(
                    503, "Cloud save failed. Reopen this case and retry."
                )
            return {"decision": row, "status": "Hindsight"}
        with memory.database() as db:
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT COUNT(*) FROM decisions").fetchone()[0] != size:
                raise HTTPException(409, "The queue changed. Reopen this case.")
            memory.insert(db, row)
    except ValueError as e:
        raise HTTPException(422, str(e))
    except sqlite3.IntegrityError:
        raise HTTPException(409, "This case has already been reviewed.")
    snapshots.pop(ticket, None)
    return {"decision": row, "status": memory.deliver(row)}


@app.get("/memory/search")
def search(q: str = ""):
    rows = memory.ledger()
    return [
        dict(**m, uses=sum(m["id"] in other["cited"] for other in rows))
        for m in rows
        if q.casefold()
        in " ".join(
            m[k]
            for k in (
                "id",
                "asset",
                "column",
                "kind",
                "reason",
                "outcome",
                "steward",
                "policy",
            )
        ).casefold()
    ]


@app.post("/memory/sync")
def sync():
    if not os.getenv("HINDSIGHT_API_URL"):
        raise HTTPException(400, "Configure Hindsight before syncing.")
    for m in memory.ledger():
        if not m["synced"] and memory.deliver(m) != "Hindsight":
            raise HTTPException(
                503, "Sync paused. Check the Hindsight connection and retry."
            )
    return {"status": "Synced"}


@app.get("/insights/learning-curve")
def insights():
    return {"on": evaluate.run(True), "off": evaluate.run(False)}


@app.post("/eval/run")
def evaluate_mode(memory: Literal["on", "off"] = "on"):
    return evaluate.run(memory == "on")


@app.post("/audit/brief")
def audit():
    rows = memory.ledger()
    decisions = [m for m in rows if m["action"] != "Example"]
    departures = sum(m["resolved"] for m in decisions)
    noun = "departure" if departures == 1 else "departures"
    summary = f"{len(decisions)} of {len(ITEMS)} reviews complete. {departures} {noun} from precedent acknowledged."
    source = "Local ledger"
    if decisions and os.getenv("HINDSIGHT_API_URL"):
        try:
            with memory.session() as remote:
                result = remote.reflect(
                    bank_id=memory.bank(),
                    query="Summarize decisions and exceptions in two sentences. Include only evidence from these ticket IDs: "
                    + ", ".join(m["id"] for m in decisions),
                    max_tokens=300,
                    **(
                        {
                            "tags": ["session:" + cloud.workspace.get()],
                            "tags_match": "all_strict",
                        }
                        if cloud.workspace.get()
                        else {}
                    ),
                )
            check(result.text)
            if result.text:
                summary += " " + result.text
                source = "Ledger + Hindsight reflection"
        except Exception:  # noqa: BLE001 - isolate failures at the optional Hindsight SDK boundary
            source = "Local ledger · reflection unavailable"
    return {"summary": summary, "source": source, "records": decisions}


if (ROOT / "web/out").exists() and not os.getenv("VERCEL"):
    app.mount("/", StaticFiles(directory=ROOT / "web/out", html=True), name="web")
