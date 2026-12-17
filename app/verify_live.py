"""Explicit read-only provider checks for a synced demo. Uses API quota."""

import asyncio
import logging
import os
import sys

from . import memory
from .band_agent import connect
from .engine import ITEMS, propose, relevant


def hindsight():
    rows = memory.ledger()
    if not all(row["synced"] for row in rows):
        raise ValueError("Pending writes")
    for index in sorted({seed[0] for seed in memory.SEEDS}):
        item = list(ITEMS.values())[index]
        hits, status = memory.recall(item, rows)
        expected = {
            row["id"] for row in relevant(item, rows) if row["action"] == "Example"
        }
        if (
            not expected
            or status != "Hindsight + local ledger"
            or not expected.issubset({r["id"] for r in hits})
        ):
            raise ValueError("Cloud recall mismatch")


def groq():
    item = ITEMS["GOV-301"]
    primary = os.environ["GROQ_MODEL"]
    backup = os.environ["GROQ_BACKUP"]
    if not primary or not backup or not os.getenv("GROQ_API_KEY"):
        raise ValueError("Groq configuration missing")
    # This standalone process tests the same recommendation path as the app.
    try:
        for model in (primary, backup):
            os.environ["GROQ_MODEL"] = model
            result = propose(item, [], live=True)
            if result["source"] != model:
                raise ValueError("Unexpected fallback")
    finally:
        os.environ["GROQ_MODEL"] = primary


def main():
    logging.disable(logging.CRITICAL)
    failed = False
    checks = [
        ("Hindsight scoped recall", hindsight),
        ("Groq primary and backup", groq),
        ("Band private agent identity", lambda: asyncio.run(connect())),
    ]
    for label, verify in checks:
        try:
            verify()
        except Exception as exc:  # noqa: BLE001 - redact provider errors and still check other services
            print(f"FAIL {label} ({type(exc).__name__})", flush=True)
            failed = True
        else:
            print(f"PASS {label}", flush=True)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
