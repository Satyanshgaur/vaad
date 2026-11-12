"""A fresh English BFCL sample for the English-regression check (docs/PREREG.md, amendment A9).

Draws from Gorilla BFCL v4 live (Apache-2.0) tasks that are in neither the dev nor the test split.
Functions and ground truth are the v4 ones. The sample is random with a fixed seed and is written
without printing any prompt: nobody reads these tasks before the pre-registered run.

    python -m harness.importers.bfcl_fresh data/external/gorilla/.../bfcl_eval/data harness/tasks
    ... --seed 20261112 --out fresh_b     # a second sample, excluding dev, test and the first
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import Any

from harness.importers.bfcl import _first_user_turn, _read_jsonl, to_expected, to_tools
from harness.schema import Message, Task, load_tasks

SEED = 20261109
SAMPLE = {"simple": 50, "multiple": 50, "parallel": 8, "parallel_multiple": 12, "irrelevance": 30}


def used_ids(tasks_dir: Path) -> set[str]:
    """Ids in dev, test and every earlier fresh sample (harness/fresh*/)."""
    ids: set[str] = set()
    paths = [tasks_dir / s / "bfcl_en.jsonl" for s in ("dev", "test")]
    paths += sorted(tasks_dir.parent.glob("fresh*/*.jsonl"))
    for path in paths:
        if path.exists():
            ids |= {t.id.split(":", 1)[1] for t in load_tasks(path)}
    return ids


def build(en_dir: Path, tasks_dir: Path, seed: int = SEED) -> list[Task]:
    skip = used_ids(tasks_dir)
    rng = random.Random(seed)
    out: list[Task] = []
    for category, n in SAMPLE.items():
        rows = _read_jsonl(en_dir / f"BFCL_v4_live_{category}.json")
        truth: dict[str, Any] = (
            {}
            if category == "irrelevance"
            else _read_jsonl(en_dir / "possible_answer" / f"BFCL_v4_live_{category}.json")
        )
        pool = sorted(
            i for i in rows if i not in skip and (category == "irrelevance" or i in truth)
        )
        for task_id in rng.sample(pool, min(n, len(pool))):
            expected = (
                [] if category == "irrelevance" else to_expected(truth[task_id]["ground_truth"])
            )
            out.append(
                Task(
                    id=f"bfcl_en:{task_id}",
                    source="bfcl_en",
                    lang="en",
                    pair_id=f"bfcl_fresh:{task_id}",
                    category=category,
                    messages=[
                        Message(role="user", content=_first_user_turn(rows[task_id]["question"]))
                    ],
                    tools=to_tools(rows[task_id]["function"]),
                    expected_calls=expected,
                    provenance="Gorilla BFCL v4 live (Apache-2.0); fresh sample, A9",
                )
            )
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m harness.importers.bfcl_fresh")
    parser.add_argument("en_dir", type=Path)
    parser.add_argument("tasks_dir", type=Path)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--out", default="fresh", help="directory next to tasks/ (fresh_b for B)")
    args = parser.parse_args(argv)
    tasks = build(args.en_dir, args.tasks_dir, args.seed)
    out_dir = args.tasks_dir.parent / args.out
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"bfcl_en_{args.out}.jsonl"
    path.write_text(
        "".join(t.model_dump_json(exclude_none=True) + "\n" for t in tasks), encoding="utf-8"
    )
    print(f"wrote {len(tasks)} tasks to {path}")
    print(json.dumps({c: sum(t.category == c for t in tasks) for c in SAMPLE}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
