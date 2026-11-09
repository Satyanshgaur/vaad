"""Side by side: the same Hindi/Hinglish payment requests, with and without the value guard.

    python examples/demo_payment.py --base-url http://127.0.0.1:8080 --model qwen3.5-4b

Needs a local OpenAI-compatible server (llama.cpp). The requests are synthetic tasks from the dev
split of the vaad value-heavy set; no user data. Add ``--seeds 4`` to see how often the bare model
gets it wrong.
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

import httpx

from vaad.guard import inspect_turn, readback

TASKS = Path(__file__).resolve().parents[1] / "harness" / "tasks" / "dev" / "value_heavy.jsonl"
IDS = ["vh:send-01:hinglish", "vh:send-02:hinglish", "vh:send-04:hinglish", "vh:ship-02:hinglish"]
RED, GREEN, DIM, BOLD, OFF = "\033[31m", "\033[32m", "\033[2m", "\033[1m", "\033[0m"


def bare_call(client: httpx.Client, args: argparse.Namespace, task: dict, seed: int) -> dict:
    body = {"model": args.model, "messages": task["messages"], "tools": task["tools"],
            "temperature": 0.7, "seed": seed, "max_tokens": 256,
            "chat_template_kwargs": {"enable_thinking": False}}  # fmt: skip
    reply = client.post(f"{args.base_url}/v1/chat/completions", json=body).json()
    calls = reply["choices"][0]["message"].get("tool_calls") or []
    if not calls:
        return {}
    fn = calls[0]["function"]
    return {fn["name"]: json.loads(fn["arguments"])}


def matches(got: dict, gold: dict) -> bool:
    """Every gold argument equals the model's (numbers compared as numbers)."""
    for name, wanted in gold.items():
        for key, value in wanted.items():
            seen = got.get(name, {}).get(key)
            if str(seen) != str(value) and str(seen) != str(
                float(value) if isinstance(value, int) else value
            ):
                return False
    return bool(got)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://127.0.0.1:8080")
    ap.add_argument("--model", default="qwen3.5-4b")
    ap.add_argument("--seeds", type=int, default=1)
    args = ap.parse_args()
    tasks = {}
    for line in TASKS.read_text(encoding="utf-8").splitlines():
        task = json.loads(line)
        tasks[task["id"]] = task
    with httpx.Client(timeout=120) as client:
        for tid in IDS:
            task = tasks[tid]
            text = task["messages"][-1]["content"]
            gold = {
                c["name"]: {k: v[0] for k, v in c["arguments"].items()}
                for c in task["expected_calls"]
            }
            print(f"\n{BOLD}User:{OFF} {text}")
            wrong = 0
            for seed in range(args.seeds):
                got = bare_call(client, args, task, seed)
                ok = matches(got, gold)
                wrong += not ok
                if seed == 0:
                    colour = GREEN if ok else RED
                    shown = json.dumps(got, ensure_ascii=False)
                    print(f"  {DIM}without vaad:{OFF} {colour}{shown}{OFF}")
            if args.seeds > 1:
                print(f"  {DIM}without vaad: wrong in {wrong} of {args.seeds} runs{OFF}")
            turn = inspect_turn(text, date.fromisoformat(task["ref_date"]))
            for finding in turn.confirm:
                print(f"  {DIM}with vaad:   {OFF} {GREEN}agent says: {readback(finding)}{OFF}")
            for finding in turn.findings:
                if finding.status == "sure" and finding not in turn.confirm:
                    print(f"  {DIM}with vaad:   {OFF} {GREEN}{finding.kind} = {finding.value}{OFF}")
            if turn.question:
                print(f"  {DIM}with vaad:   {OFF} {GREEN}agent asks: {turn.question}{OFF}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
