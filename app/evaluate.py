"""Isolated, reproducible replay. No API calls or writes to the demo database."""

from collections import defaultdict
from datetime import date
from itertools import combinations

from .engine import ITEMS, ROOT, propose, read, scope
from .memory import record

DAY = date(2026, 12, 17)


def percent(values):
    return round(100 * sum(values) / len(values), 1) if values else 0


def run(memory):
    truth = read("data/ground_truth.json")
    sandbox = []
    matches = []
    overflags = []
    citations = []
    errors = []
    groups = defaultdict(list)
    for ticket, i in ITEMS.items():
        result = propose(i, sandbox, DAY)
        outcome = result["recommendation"]
        answer = truth[ticket]
        groups[scope(i)].append(outcome)
        matches.append(outcome == answer["outcome"])
        if not matches[-1]:
            errors.append(ticket)
        if answer["outcome"] == "Non-personal":
            overflags.append(outcome == "Personal")
        citations.append(bool(result["memory_citations"]))
        if memory:
            sandbox.insert(0, record(i, answer["outcome"], answer["reason"], "Replay"))
    pairs = [a == b for g in groups.values() for a, b in combinations(g, 2)]
    return {
        "accuracy": percent(matches),
        "falsePositive": percent(overflags),
        "consistency": percent(pairs),
        "citation": percent(citations),
        "edit": percent([not v for v in matches]),
        "steps": len(matches) + len(errors),
        "count": len(matches),
        "errors": errors,
        "curve": [percent(matches[k - 10 : k]) for k in range(10, len(matches) + 1)],
    }


def report():
    from PIL import Image, ImageDraw, ImageFont

    off, on = run(False), run(True)
    doc = ROOT / "docs"
    lines = [
        "# Evaluation",
        "",
        f"Local rules on {DAY}, with an empty in-process eval-sandbox for each pass. Both runs use the same ordered {len(ITEMS)} synthetic cases. Only the memory run receives earlier ground-truth corrections after scoring. No demo seeds, Groq or hosted Hindsight participate.",
        "",
        "| Metric | Off | On |",
        "|---|---:|---:|",
    ]
    for key, label in [
        ("accuracy", "Exact agreement"),
        ("falsePositive", "False positives"),
        ("consistency", "Pairwise consistency"),
        ("citation", "Cited decisions"),
        ("edit", "Edits needed"),
        ("steps", "Review steps"),
    ]:
        suffix = "" if key == "steps" else "%"
        lines.append(f"| {label} | {off[key]}{suffix} | {on[key]}{suffix} |")
    lines += [
        "",
        "![Rolling ten-case agreement](learning.png)",
        "",
        "False positives count personal labels on benign fields. Consistency compares every pair with the same review scope. A citation means a scoped, active precedent was available. Steps count one review per case plus one correction per mismatch. These are simulated actions, not measured time.",
        "",
        "The fixture deliberately repeats conventions across related tables. Agreement on these labels cannot establish real-world accuracy. Consistency can fall when a steward corrects an initially consistent mistake. The first encounter with each pattern has no prior example.",
        "",
        "Misses with memory on — " + ", ".join(on["errors"]),
        "",
        "Misses with memory off — " + ", ".join(off["errors"]),
    ]
    (doc / "EVAL_RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    im = Image.new("RGB", (900, 380), "white")
    draw = ImageDraw.Draw(im)

    def label(x, y, s, color="#424b67"):
        draw.text((x, y), s, fill=color, font=ImageFont.load_default(size=19))

    label(25, 18, "Agreement over the last 10 cases")
    for y in range(0, 101, 25):
        h = 320 - y * 2.4
        draw.line((88, h, 855, h), fill="#e4e6ed")
        label(25, h - 10, str(y) + "%")
    for x in range(10, 61, 10):
        label(78 + (x - 10) * 15, 335, str(x))
    for data, color, name, x in [
        (off, "#76829a", "Memory off", 570),
        (on, "#6149d8", "Memory on", 715),
    ]:
        label(x, 18, name, color)
        draw.line(
            [(88 + j * 15, 320 - y * 2.4) for j, y in enumerate(data["curve"])],
            fill=color,
            width=4,
        )
    im.save(doc / "learning.png")
    print("\n".join(lines[:12]))


if __name__ == "__main__":
    report()
