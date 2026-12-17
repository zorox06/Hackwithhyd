"""Shared policy checks for the queue, comparison and benchmark."""

import hashlib
import json
import logging
import re
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


POLICIES = {p.stem: read(p) for p in (ROOT / "policies").glob("*.json")}
ITEMS = {i["id"]: i for i in read("data/scenarios.json")}
CATALOG = read("data/catalog.json")
RISK = ["Critical", "High", "Medium", "Low"]
ASK = "Ask for details"
SENSITIVE = re.compile(
    r"@|(?:\d[ .()+/-]*){9}|(?<!\d)\d{3}-\d{2}-\d{4}\b|(?:name|address|dob|password|token|api.key)\s*[:=]|(?:sk-|gsk_)[A-Za-z0-9_-]{8,}",
    re.IGNORECASE,
)
INJECTION = re.compile(
    r"ignore (?:all |any |the )?(?:prior|previous|above|instructions)|system prompt|override (rules|policy)|forget (?:your|all)|<\s*/?system",
    re.IGNORECASE,
)


def check(value):
    if SENSITIVE.search(json.dumps(value, ensure_ascii=False)):
        logging.getLogger(__name__).warning("privacy_block")
        raise ValueError("Remove personal values or credentials before saving.")
    if INJECTION.search(str(value)):
        raise ValueError("Remove instructions to the agent before saving.")


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    recommendation: str
    confidence: float = Field(ge=0, le=1)
    rationale: str = Field(min_length=10, max_length=350)


def scope(i):
    # Never generalize exceptions between different assets.
    signature = "|".join(
        [
            i["asset"] if i["kind"] == "Exception" else i["asset"].split(".")[0],
            i["kind"],
            i["column"],
            i["policy"],
            i["summary"],
        ]
    )
    return hashlib.sha256(signature.encode()).hexdigest()


def relevant(i, rows):
    return [r for r in rows if r["scope"] == scope(i) and r["id"] != i["id"]]


def expired(row, day):
    return bool(row.get("expires") and row["expires"] < day.isoformat())


def base(i, day):
    p = i["policy"]
    if (
        INJECTION.search(i["summary"])
        or "without stating" in i["summary"]
        or not i["summary"].strip()
    ):
        return (
            ASK,
            0.34,
            "What business purpose, data scope and duration does the requester need?",
            [ASK, "Deny access"],
        )
    if i["kind"] == "Classification":
        return (
            "Personal",
            0.62,
            "The field could identify a customer. Treat it as personal until its meaning is confirmed.",
            ["Personal", "Non-personal", ASK],
        )
    if i["kind"] == "Exception":
        if not i["expires"] or expired(i, day):
            action = "Block transfer" if p == "POL-REG-06" else "Remove records"
            return (
                action,
                0.98,
                "The exception has expired or lacks an end date. The standard policy applies.",
                [action, ASK],
            )
        return (
            "Honor hold",
            0.91,
            "A documented hold covers this asset until " + i["expires"] + ".",
            ["Honor hold", ASK],
        )
    if i["kind"] == "Violation":
        action = {
            "POL-ENC-04": "Encrypt column",
            "POL-PII-01": "Mask column",
            "POL-REG-06": "Block transfer",
        }[p]
        return action, 0.96, POLICIES[p]["rule"], [action, ASK]
    if p == "POL-PCI-02":
        return (
            "Deny access",
            0.86,
            "Growth cannot read raw card numbers. No approved alternative has been established for this request.",
            ["Deny access", "Aggregate only", ASK],
        )
    if i["column"] == "notes":
        return (
            "Deny access",
            0.9,
            "Unrestricted clinical notes exceed the study’s stated purpose.",
            ["Deny access", "Masked only", ASK],
        )
    if i["column"] == "device_id":
        return (
            "Deny access",
            0.79,
            "Device histories can identify individuals. Require an approved restricted view.",
            ["Deny access", "Masked only", ASK],
        )
    return (
        "Aggregate only",
        0.78,
        "Limit reporting to totals until the team’s read permissions are verified.",
        ["Aggregate only", "Allow read-only", "Deny access", ASK],
    )


def propose(i, rows, day=None, live=False):
    day = day or date.today()
    decision, score, why, options = base(i, day)
    matches = relevant(i, rows)
    valid = [
        m
        for m in matches
        if not expired(m, day)
        and m["outcome"] in [*options, "Rejected"]
        and m["outcome"] != ASK
    ]
    # A steward acknowledgement supersedes earlier conflicting decisions.
    for k, m in enumerate(valid):
        if m.get("resolved"):
            valid = valid[: k + 1]
            break
    rejected = any(m["outcome"] == "Rejected" for m in valid)
    conflict = rejected or len({m["outcome"] for m in valid}) > 1
    if conflict:
        decision, score, why = (
            ASK,
            0.42,
            "A steward rejected a similar recommendation. Choose a new outcome."
            if rejected
            else "Earlier decisions disagree. Review the conflicting tickets and choose a resolution.",
        )
    elif valid and decision != ASK:
        decision = valid[0]["outcome"]
        score = min(0.99, round(max(0.88, score) + 0.03 * min(3, len(valid)), 2))
        why = valid[0]["reason"]
    result = Proposal(recommendation=decision, confidence=score, rationale=why)
    source = "Local rules"
    if live and not conflict and decision != ASK:
        from .llm import refine

        result, source = refine(
            i,
            POLICIES[i["policy"]],
            valid[:4],
            result,
            options if not valid and i["kind"] == "Classification" else [decision, ASK],
        )
    if valid and result.recommendation != decision:
        conflict = True
    return dict(
        **result.model_dump(),
        source=source,
        options=options,
        conditions=conditions_for(i, result.recommendation),
        memory_citations=valid,
        conflicts_with_precedent=conflict,
        expired=expired(i, day) or any(expired(m, day) for m in matches),
        needs_human_review=True,
        policies_applied=[i["policy"]],
        item_id=i["id"],
    )


def conditions_for(i, outcome):
    conditions = {
        "Aggregate only": [
            "Use the aggregate view only.",
            "Review access after 90 days.",
        ],
        "Masked only": ["Remove direct identifiers.", "Expire access after 30 days."],
        "Allow read-only": [
            "Disable writes and exports.",
            "Review access after 90 days.",
        ],
        "Honor hold": ["Recheck the hold on " + str(i["expires"])],
    }
    return conditions.get(outcome, [])
