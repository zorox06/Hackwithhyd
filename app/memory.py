"""SQLite decision ledger and optional Hindsight recall and delivery."""

import json
import logging
import os
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime

from fastapi import HTTPException

from .cloud import workspace
from .engine import ITEMS, check, relevant, scope

SEEDS = [
    (
        0,
        221,
        "Aggregate only",
        "Growth can use the weekly aggregate view for 90 days. Raw card numbers stay restricted.",
    ),
    (
        0,
        183,
        "Aggregate only",
        "Weekly totals met the same churn reporting need without revealing card details.",
    ),
    (
        0,
        156,
        "Aggregate only",
        "The payments team approved aggregate reporting for Growth.",
    ),
    (1, 242, "Mask column", "Mask customer email before exposing analytics sessions."),
    (1, 196, "Mask column", "Use a stable pseudonym to count returning visitors."),
    (
        2,
        208,
        "Non-personal",
        "Marketing uses ref_code for campaigns shared across many customers.",
    ),
    (
        3,
        229,
        "Deny access",
        "Clinical notes contain more information than this research study needs.",
    ),
    (
        5,
        195,
        "Personal",
        "Customer operations can link this reference to an individual.",
    ),
    (
        7,
        215,
        "Allow read-only",
        "Finance has a standing mandate for reconciled totals.",
    ),
    (7, 169, "Aggregate only", "Finance previously received summary reports only."),
    (8, 204, "Block transfer", "The destination is outside the approved region."),
    (10, 219, "Masked only", "Funnel analysis only needs pseudonymous sessions."),
]


def record(i, outcome, reason, action, citations=(), resolved=False):
    return {
        "id": i["id"],
        "asset": i["asset"],
        "column": i["column"],
        "scope": scope(i),
        "kind": i["kind"],
        "policy": i["policy"],
        "expires": i["expires"],
        "steward": "Priya",
        "action": action,
        "outcome": outcome,
        "reason": reason,
        "cited": [m["id"] for m in citations],
        "resolved": resolved,
        "created": datetime.now(UTC).isoformat(timespec="seconds"),
    }


def examples():
    for day, (index, number, outcome, reason) in enumerate(
        sorted(SEEDS, key=lambda r: r[1]), 1
    ):
        row = record(list(ITEMS.values())[index], outcome, reason, "Example")
        row.update(id=f"GOV-{number}", created=f"2026-11-{day:02}T09:00:00+00:00")
        yield row


@contextmanager
def database():
    db = sqlite3.connect(os.getenv("GOVERNMIND_DB", "governmind.sqlite"), timeout=10)
    try:
        with db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS decisions (id TEXT PRIMARY KEY, body TEXT NOT NULL, synced INTEGER DEFAULT 0)"
            )
            if not db.execute("SELECT 1 FROM decisions LIMIT 1").fetchone():
                for row in examples():
                    insert(db, row)
                db.commit()
            yield db
    finally:
        db.close()


def insert(db, row):
    check({k: v for k, v in row.items() if k != "scope"})
    db.execute(
        "INSERT INTO decisions(id,body) VALUES(?,?)", (row["id"], json.dumps(row))
    )


def ledger():
    if space := workspace.get():
        # A dedicated public bank is seeded once before deploying.
        seeds = [dict(row, synced=True) for row in examples()][::-1]
        if space == "band":
            return seeds
        try:
            with session() as remote:
                docs = remote.list_documents(
                    bank_id=bank(),
                    tags=["session:" + space],
                    tags_match="all_strict",
                    limit=len(ITEMS),
                )
            decisions = []
            for doc in docs.items:
                if (
                    not doc.id.startswith(space + "-")
                    or "session:" + space not in doc.tags
                ):
                    continue
                row = json.loads(doc.document_metadata["record"])
                if row["id"] in ITEMS and doc.id == space + "-" + row["id"]:
                    decisions.append(dict(row, synced=True))
            return (
                sorted(decisions, key=lambda row: row["created"], reverse=True) + seeds
            )
        except Exception:  # noqa: BLE001 - do not reset a session on a provider outage
            raise HTTPException(
                503, "Cannot load cloud decisions. Please retry."
            ) from None
    with database() as db:
        return [
            dict(json.loads(body), synced=bool(synced))
            for body, synced in db.execute(
                "SELECT body,synced FROM decisions ORDER BY rowid DESC"
            )
        ]


def client():
    url = os.getenv("HINDSIGHT_API_URL")
    if url:
        from hindsight_client import Hindsight

        return Hindsight(
            base_url=url,
            api_key=os.getenv("HINDSIGHT_API_KEY") or None,
            timeout=40,
            max_attempts=1,
        )


@contextmanager
def session():
    # The SDK binds its HTTP session to the calling thread's event loop.
    remote = client()
    try:
        yield remote
    finally:
        if remote is not None:
            remote.close()


def bank():
    return os.getenv("HINDSIGHT_BANK") or "org-governance"


def tag(key):
    return "scope:" + key[:20]


def deliver(row):
    check({k: v for k, v in row.items() if k != "scope"})
    try:
        with session() as remote:
            if not remote:
                return "Local memory"
            meta = {
                k: row[k]
                for k in (
                    "id",
                    "asset",
                    "column",
                    "steward",
                    "outcome",
                    "policy",
                    "kind",
                )
            }
            if row["expires"]:
                meta["expires"] = row["expires"]
            space = workspace.get()
            document = row["id"]
            tags = [tag(row["scope"]), *[k + ":" + v for k, v in meta.items()]]
            if space:
                document = space + "-" + document
                meta["record"] = json.dumps(row)
                tags = ["session:" + space, space + ":" + tag(row["scope"])]
            response = remote.retain(
                bank_id=bank(),
                document_id=document,
                content=f"{row['id']} for {row['asset']}.{row['column']} under {row['policy']}. Decision {row['outcome']}. {row['reason']}",
                metadata=meta,
                tags=tags,
            )
        if not response.success:
            raise RuntimeError()
        if workspace.get():
            return "Hindsight"
        with database() as db:
            db.execute("UPDATE decisions SET synced=1 WHERE id=?", (row["id"],))
        return "Hindsight"
    except Exception:  # noqa: BLE001 - isolate failures at the optional Hindsight SDK boundary
        logging.getLogger(__name__).warning("retain_pending")
        return "Memory offline · saved locally"


def recall(i, rows):
    cached = relevant(i, rows)
    try:
        with session() as remote:
            if not remote:
                return cached, "Local memory"
            check(i["summary"])
            space = workspace.get()
            tags = [tag(scope(i))]
            if space:
                tags.append(space + ":" + tag(scope(i)))
            response = remote.recall(
                bank_id=bank(),
                query=i["summary"],
                tags=tags,
                tags_match="any_strict" if space else "all_strict",
                max_tokens=1600,
            )
        ids = {m.document_id for m in response.results}
        if space:
            prefix = space + "-"
            ids = {
                doc.removeprefix(prefix)
                for doc in ids
                if doc and doc.startswith((prefix, "GOV-"))
            }
        # Accept only evidence traceable to this ledger. Keep unsent writes available.
        return [
            m for m in cached if m["id"] in ids or not m["synced"]
        ], "Hindsight + local ledger"
    except Exception:  # noqa: BLE001 - isolate failures at the optional Hindsight SDK boundary
        logging.getLogger(__name__).warning("recall_offline")
        return cached, "Memory offline · local ledger"
