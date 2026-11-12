"""Simulated-ASR stress test of the verifier on dev value-heavy Hinglish tasks (CPU only).

For each value field the gold value is checked against the corrupted turn with `check_argument`, the
same call the gateway's verify step makes when the model returned the correct value:
  agree      the value survives (good)
  kept       nothing in the turn supports or contradicts it ("ungrounded"): the gateway keeps it
  flagged    the check is ambiguous or only weakly contradicts it: the gateway would ask
  corrupt    the check "repairs" a correct value with a different one at confidence >= 0.9 (bad)
Corruptions imitate ASR output; they are simulated, not recorded speech. Dev tasks only.

python scripts/asr_stress.py
"""

from __future__ import annotations

import random
import re
from datetime import date
from pathlib import Path

from harness.metrics import bootstrap_ci
from harness.schema import Task, load_tasks
from vaad.canon import check_argument, field_kind
from vaad.canon.numbers import find_numbers

FILLERS = ["umm", "matlab", "haan", "toh", "acha"]


def char_edit(text: str, rng: random.Random) -> str:
    out = []
    for word in text.split():
        if len(word) >= 4 and rng.random() < 0.15:
            i = rng.randrange(1, len(word) - 1)
            kind = rng.choice(["swap", "drop", "dup"])
            if kind == "swap":
                word = word[:i] + word[i + 1] + word[i] + word[i + 2 :]
            elif kind == "drop":
                word = word[:i] + word[i + 1 :]
            else:
                word = word[:i] + word[i] + word[i:]
        out.append(word)
    return " ".join(out)


def drop(text: str, rng: random.Random) -> str:
    words = text.split()
    kept = [w for w in words if rng.random() > 0.07]
    return " ".join(kept or words)


def fill(text: str, rng: random.Random) -> str:
    out: list[str] = []
    for word in text.split():
        if rng.random() < 0.08:
            out.append(rng.choice(FILLERS))
        out.append(word)
        if rng.random() < 0.05:
            out.append(word)
    return " ".join(out)


def merge(text: str, rng: random.Random) -> str:
    words, out, i = text.split(), [], 0
    while i < len(words):
        if i + 1 < len(words) and rng.random() < 0.08:
            out.append(words[i] + words[i + 1])
            i += 2
        else:
            out.append(words[i])
            i += 1
    return " ".join(out)


def digitize(text: str, rng: random.Random) -> str:
    del rng  # deterministic: what an ASR "number normalizer" would do to spoken numbers
    for m in sorted(find_numbers(text), key=lambda x: -x.start):
        if not re.fullmatch(r"[\d\s,.]+", text[m.start : m.end]) and m.confidence >= 0.9:
            value = int(m.value) if float(m.value) == int(m.value) else m.value
            text = text[: m.start] + str(value) + text[m.end :]
    return text


def combined(text: str, rng: random.Random) -> str:
    return fill(drop(char_edit(text, rng), rng), rng)


PERTURBATIONS = {
    "clean": lambda t, r: t,
    "spelling noise": char_edit,
    "dropped words": drop,
    "fillers and repeats": fill,
    "merged words": merge,
    "numbers as digits": digitize,
    "combined (spelling+drop+fillers)": combined,
}


def fields(task: Task) -> list[tuple[str, dict[str, object], object]]:
    schemas = {
        t["function"]["name"]: t["function"]["parameters"].get("properties", {}) for t in task.tools
    }
    out = []
    for call in task.expected_calls:
        for name, accepted in call.arguments.items():
            schema = schemas.get(call.name, {}).get(name)
            if isinstance(schema, dict) and accepted and field_kind(name, schema) != "other":
                out.append((name, schema, accepted[0]))
    return out


def outcome(task: Task, turn: str) -> list[str]:
    ref = task.ref_date or date(2026, 10, 24)
    results = []
    for name, schema, gold in fields(task):
        check = check_argument(name, schema, gold, turn, ref)
        if check is not None and check.status == "agree":
            results.append("agree")
        elif check is not None and check.status == "repair" and check.confidence >= 0.9:
            results.append("corrupt")
        elif check is not None and check.status == "ungrounded":
            results.append("kept")
        else:
            results.append("flagged")
    return results


def main(draws: int = 40) -> None:
    tasks = [
        t
        for t in load_tasks(Path("harness/tasks/dev"))
        if t.source == "value_heavy" and t.lang == "hinglish"
    ]
    print(
        f"# Simulated-ASR stress test: {len(tasks)} dev Hinglish value-heavy tasks, {draws} corruptions each\n"
    )
    print(
        "| corruption | survives | kept (unsupported) | flagged (asks) | corrupted (bad) | fields |\n|---|---|---|---|---|---|"
    )
    for name, fn in PERTURBATIONS.items():
        per_task: dict[str, list[list[str]]] = {}
        for t_index, task in enumerate(tasks):
            text = [m.content for m in task.messages if m.role == "user"][-1]
            for d in range(1 if name == "clean" or name == "numbers as digits" else draws):
                rng = random.Random(f"{name}:{t_index}:{d}")
                per_task.setdefault(task.id, []).append(outcome(task, fn(text, rng)))
        cells, total = [], 0
        for label in ("agree", "kept", "flagged", "corrupt"):
            shares = []
            for runs in per_task.values():
                flat = [o for run in runs for o in run]
                if not flat:
                    continue  # tasks with no checkable value field
                shares.append(flat.count(label) / max(len(flat), 1))
            m, lo, hi = bootstrap_ci(shares)
            cells.append(f"{100 * m:.1f}% [{100 * lo:.1f}, {100 * hi:.1f}]")
        total = sum(len(o) for runs in per_task.values() for o in runs)
        print(f"| {name} | {cells[0]} | {cells[1]} | {cells[2]} | {cells[3]} | {total} |")


if __name__ == "__main__":
    main()
