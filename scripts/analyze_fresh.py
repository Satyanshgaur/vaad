"""Analysis of the A9 fresh English run (docs/PREREG.md): E1 pooled, E2 per model, wrong-value rates.

python scripts/analyze_fresh.py
"""

from __future__ import annotations

from pathlib import Path

from harness.compare import load_trials, task_scores
from harness.metrics import bootstrap_ci, paired_bootstrap_ci
from harness.schema import load_tasks

R = Path("harness/reports")
MODELS = ["qwen3.5-4b", "granite-4.0-micro", "ministral-3-3b"]
FRESH = Path("harness/fresh")


def _fmt(m: float, lo: float, hi: float) -> str:
    return f"{100 * m:+.1f} [{100 * lo:+.1f}, {100 * hi:+.1f}]"


def main() -> None:
    ids = sorted(t.id for t in load_tasks(FRESH) if t.expected_calls)  # tasks that should call
    irrelevant = sorted(t.id for t in load_tasks(FRESH) if not t.expected_calls)
    runs = {(m, a): load_trials(R / f"fresh-{m}-{a}" / "results.jsonl") for m in MODELS
            for a in ("off", "annotate", "both")}  # fmt: skip
    print(
        f"# A9 fresh English run: {len(ids)} calling tasks, {len(irrelevant)} irrelevance tasks\n"
    )
    print("## E2 per model, mode minus off, pass^4 points (all tasks incl. irrelevance)\n")
    print("| arm | " + " | ".join(MODELS) + " |\n|---|---|---|---|")
    every = ids + irrelevant
    pooled: dict[str, list[list[float]]] = {"annotate": [], "both": []}
    for arm in ("annotate", "both"):
        cells = []
        for m in MODELS:
            a, b = runs[(m, arm)], runs[(m, "off")]
            keep = [i for i in every if i in a and i in b]
            ta, tb = task_scores(a, keep), task_scores(b, keep)
            cells.append(_fmt(*paired_bootstrap_ci(ta, tb)) + f" (n={len(keep)})")
            pooled[arm].append([x - y for x, y in zip(ta, tb, strict=True)])
        print(f"| {arm} | " + " | ".join(cells) + " |")
    print("\n## E1 pooled over models (mean per-task change across the three models)\n")
    for arm, per_model in pooled.items():
        mean = [sum(col) / len(col) for col in zip(*per_model, strict=True)]
        print(f"{arm} - off: {_fmt(*bootstrap_ci(mean))}  (n={len(mean)} tasks)")
    print(
        "\n## Wrong-value and flag rates\n\n| model | arm | pass^4 | wrong | flagged |\n|---|---|---|---|---|"
    )
    for m in MODELS:
        for arm in ("off", "annotate", "both"):
            rows = [r for v in runs[(m, arm)].values() for r in v]
            p4 = sum(task_scores(runs[(m, arm)], every)) / len(every)
            wv = sum(bool(r["wrong_value"]) for r in rows) / len(rows)
            fl = sum(bool(r["flagged"]) for r in rows) / len(rows)
            print(f"| {m} | {arm} | {100 * p4:.1f} | {100 * wv:.1f}% | {100 * fl:.1f}% |")
    print("\n## Irrelevance tasks: share of trials that wrongly called a tool\n")
    for m in MODELS:
        cells = []
        for arm in ("off", "annotate", "both"):
            rows = [r for i in irrelevant for r in runs[(m, arm)].get(i, [])]
            cells.append(
                f"{arm} {100 * sum(not r['correct'] for r in rows) / max(len(rows), 1):.1f}%"
            )
        print(f"{m}: " + ", ".join(cells))


if __name__ == "__main__":
    main()
