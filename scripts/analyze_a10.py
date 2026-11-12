"""Analysis of the Kaggle job for A10 (language gate) and A11 (larger model), per docs/PREREG.md.

python scripts/analyze_a10.py [REPORT_DIR]      # default harness/reports
Prefixes: a10-<model>-<arm> (fresh B English), g3-<model>-<arm> (dev value-heavy + Hinglish).
"""

from __future__ import annotations

import sys
from pathlib import Path

from harness.compare import load_trials, task_scores
from harness.metrics import bootstrap_ci, paired_bootstrap_ci
from harness.schema import load_tasks
from vaad.router.langid import detect

R = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("harness/reports")
SMALL = ["qwen3.5-4b", "granite-4.0-micro", "ministral-3-3b"]
FRESH_B = Path("harness/fresh_b")
DEV = Path("harness/tasks/dev")


def fmt(m: float, lo: float, hi: float) -> str:
    return f"{100 * m:+.1f} [{100 * lo:+.1f}, {100 * hi:+.1f}]"


def trials(prefix: str, model: str, arm: str) -> dict[str, list[dict[str, object]]]:
    return load_trials(R / f"{prefix}-{model}-{arm}" / "results.jsonl")


def rate(runs: dict[str, list[dict[str, object]]], ids: list[str], field: str) -> float:
    vals = [bool(r[field]) for i in ids for r in runs.get(i, [])]
    return sum(vals) / max(len(vals), 1)


def a10() -> None:
    tasks = load_tasks(FRESH_B)
    every = sorted(t.id for t in tasks)
    non_english = [
        t.id
        for t in tasks
        if detect([m.content for m in t.messages if m.role == "user"][-1]).lang.value != "en"
    ]
    print(
        f"# A10: fresh English B, {len(every)} tasks; detector labels {len(non_english)} non-English\n"
    )
    print("## G2 per model, `both` (gated) minus `off`, pass^4 points\n")
    print(
        "| model | both - off | off pass^4 | both pass^4 | wrong off / both | flagged off / both |"
    )
    print("|---|---|---|---|---|---|")
    per_model = []
    for m in SMALL:
        off, both = trials("a10", m, "off"), trials("a10", m, "both")
        keep = [i for i in every if i in off and i in both]
        to, tb = task_scores(off, keep), task_scores(both, keep)
        per_model.append([b - o for b, o in zip(tb, to, strict=True)])
        print(
            f"| {m} | {fmt(*paired_bootstrap_ci(tb, to))} (n={len(keep)}) | {100 * sum(to) / len(to):.1f} | "
            f"{100 * sum(tb) / len(tb):.1f} | {100 * rate(off, keep, 'wrong_value'):.1f}% / "
            f"{100 * rate(both, keep, 'wrong_value'):.1f}% | {100 * rate(off, keep, 'flagged'):.1f}% / "
            f"{100 * rate(both, keep, 'flagged'):.1f}% |"
        )
    mean = [sum(col) / len(col) for col in zip(*per_model, strict=True)]
    m, lo, hi = bootstrap_ci(mean)
    print(
        f"\n## G1 pooled (mean over models of per-task both - off): {fmt(m, lo, hi)}, n={len(mean)} tasks"
    )
    print(f"**G1 {'MET' if 100 * lo >= -3 else 'NOT MET'}** (lower bound {100 * lo:+.1f} vs -3)\n")


def g3_a11() -> None:
    tasks = {t.id: t for t in load_tasks(DEV) if t.source in ("value_heavy", "bfcl_hinglish")}
    sets = {
        "value-heavy Hinglish": sorted(
            i for i, t in tasks.items() if t.source == "value_heavy" and t.lang == "hinglish"
        ),
        "value-heavy (all langs)": sorted(i for i, t in tasks.items() if t.source == "value_heavy"),
        "BFCL Hinglish": sorted(i for i, t in tasks.items() if t.source == "bfcl_hinglish"),
        "all 126 dev tasks": sorted(tasks),
    }
    models = [*SMALL, "qwen3.5-9b"]
    print("# G3 / A11: dev value-heavy and Hinglish, mode minus `off` (pass^4 points) and levels\n")
    for name, ids in sets.items():
        print(
            f"\n## {name} (n={len(ids)})\n\n| model | off pass^4 | annotate - off | both - off | off wrong-value |"
        )
        print("|---|---|---|---|---|")
        for m in models:
            try:
                off = trials("g3", m, "off")
                cells = []
                for arm in ("annotate", "both"):
                    a = trials("g3", m, arm)
                    keep = [i for i in ids if i in a and i in off]
                    cells.append(
                        fmt(*paired_bootstrap_ci(task_scores(a, keep), task_scores(off, keep)))
                    )
                keep = [i for i in ids if i in off]
                lvl = sum(task_scores(off, keep)) / len(keep)
                print(
                    f"| {m} | {100 * lvl:.1f} | {cells[0]} | {cells[1]} | {100 * rate(off, keep, 'wrong_value'):.1f}% |"
                )
            except FileNotFoundError:
                print(f"| {m} | not run | | | |")


if __name__ == "__main__":
    try:
        a10()
    except FileNotFoundError as error:
        print(f"A10 not available yet: {error}")
    g3_a11()
