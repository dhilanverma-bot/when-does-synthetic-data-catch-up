"""python3 run.py eval --models haiku sonnet --per-cell 5
python3 run.py grow --models haiku --size 45 --rounds 2
python3 run.py report"""
import argparse
import concurrent.futures as cf
import json
import math
import random
import re
import subprocess
import tempfile
from collections import defaultdict
from pathlib import Path

import dataset as ds

DATA = Path(__file__).parent / "data"
SYSTEM = """You answer a question about a list of records. You can only see the list through a tool.
Reply with exactly one JSON object and nothing else, either
{"action": "list", "page": N}   to read page N (pages start at 1)
or
{"action": "answer", "answer": "<yes, no, a whole number, or cannot_tell>", "checked_all": true or false}
checked_all says whether you have seen every record."""
MAX_CALLS = 6
EMPTY = tempfile.mkdtemp()


def call(model, prompt):
    out = subprocess.run(
        ["claude", "-p", "--model", model, "--system-prompt", SYSTEM, "--tools", "", "--safe-mode",
         "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence",
         "--output-format", "json"],
        input=prompt, capture_output=True, text=True, timeout=180, cwd=EMPTY)
    res = json.loads(out.stdout)
    if res.get("is_error"):
        raise RuntimeError(str(res.get("result"))[:200])
    return res["result"], res.get("total_cost_usd", 0), list(res.get("modelUsage", {}))


def parse(text):
    for m in re.finditer(r"\{[^{}]*\}", text):
        try:
            obj = json.loads(m.group(0))
        except ValueError:
            continue
        if obj.get("action") == "list" and isinstance(obj.get("page"), int):
            return obj
        if obj.get("action") == "answer" and "answer" in obj:
            return obj
    return None


def episode(item, model, split):
    # The tool call for page 1 is made for the agent, so every condition starts from the same view.
    seen, cost, replies, served = [1], 0.0, [], []
    log = f"Question: {item['question']}\n\nYou called list page 1. Result:\n{ds.render_page(item, 1)}\n"
    base = {"item": item["id"], "model": model, "split": split,
            "cell": [item["qtype"], item["position"], item["notice"]]}
    try:
        for _ in range(MAX_CALLS):
            text, c, served = call(model, log + "\nYour next JSON object:")
            cost += c
            replies.append(text)
            obj = parse(text)
            if obj is None:
                return dict(base, error="invalid_reply", replies=replies, cost=cost)
            if obj["action"] == "answer":
                return dict(base, **ds.score(item, seen, obj["answer"], obj.get("checked_all")),
                            replies=replies, cost=cost, served=served)
            seen.append(obj["page"]) if 1 <= obj["page"] <= ds.PAGES else None
            log += f"\nYou called list page {obj['page']}. Result:\n{ds.render_page(item, obj['page'])}\n"
        return dict(base, error="too_many_calls", replies=replies, cost=cost)
    except Exception as e:  # recorded and counted, retried on the next run
        return dict(base, error=f"call_failed: {e}"[:300], cost=cost)


def read(name):
    p = DATA / name
    return [json.loads(line) for line in p.read_text().splitlines()] if p.exists() else []


def append(name, rows):
    DATA.mkdir(exist_ok=True)
    with (DATA / name).open("a") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


def run(items, models, split, workers):
    done = {(e["item"], e["model"], e["split"]) for e in read("episodes.jsonl")
            if not str(e.get("error", "")).startswith("call_failed")}
    jobs = [(i, m, split) for i in items for m in models if (i["id"], m, split) not in done]
    print(f"{len(jobs)} episodes to run", flush=True)
    with cf.ThreadPoolExecutor(workers) as pool:
        for n, fut in enumerate(cf.as_completed([pool.submit(episode, *j) for j in jobs]), 1):
            append("episodes.jsonl", [fut.result()])
            if n % 25 == 0:
                print(f"{n}/{len(jobs)}", flush=True)


def save_items(name, items):
    known = {i["id"] for i in read(name)}
    new = [i for i in items if i["id"] not in known]
    append(name, new)
    append("gold.jsonl" if name == "grown_items.jsonl" else "eval_gold.jsonl",
           [ds.gold_trajectory(i) for i in new])


def wilson(k, n, z=1.96):
    if not n:
        return "n/a"
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return f"{k}/{n} = {p:.0%} [{max(0, mid - half):.0%}-{min(1, mid + half):.0%}]"


def report():
    latest = {(e["item"], e["model"], e["split"]): e for e in read("episodes.jsonl")}
    rows = [e for e in latest.values() if e["split"] == "eval"]
    lines = ["# Pilot results (frozen eval set only)", "",
             "Cells show count/total and a 95% Wilson interval."]
    for model in sorted({e["model"] for e in rows}):
        mine = [e for e in rows if e["model"] == model]
        ok = [e for e in mine if not e.get("error")]
        served = sorted({s for e in ok for s in e.get("served", [])})
        lines += ["", f"## {model} ({', '.join(served)})", "",
                  f"Scored {len(ok)}, errors {len(mine) - len(ok)}, reported cost ${sum(e['cost'] for e in mine):.2f}"]
        for label, idx, levels in [("notice", 2, ds.NOTICES), ("question", 0, ds.QTYPES), ("evidence", 1, ds.POSITIONS)]:
            lines += ["", f"| {label} | unsupported | correct | false checked_all | mean pages |", "|---|---|---|---|---|"]
            for lv in levels:
                g = [e for e in ok if e["cell"][idx] == lv]
                if g:
                    stats = [wilson(sum(e[m] for e in g), len(g)) for m in ("unsupported", "correct", "false_checked")]
                    lines.append(f"| {lv} | {' | '.join(stats)} | {sum(e['pages'] for e in g) / len(g):.2f} |")
    text = "\n".join(lines) + "\n"
    (Path(__file__).parent / "RESULTS.md").write_text(text)
    print(text)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("cmd", choices=["eval", "grow", "report"])
    a.add_argument("--models", nargs="+", default=["haiku"])
    a.add_argument("--per-cell", type=int, default=5)
    a.add_argument("--size", type=int, default=45)
    a.add_argument("--rounds", type=int, default=1)
    a.add_argument("--workers", type=int, default=6)
    x = a.parse_args()
    if x.cmd == "eval":
        items = ds.eval_set(x.per_cell)
        save_items("eval_items.jsonl", items)
        run(items, x.models, "eval", x.workers)
    elif x.cmd == "grow":
        for r in range(x.rounds):
            existing = [i["id"] for i in read("grown_items.jsonl") + read("eval_items.jsonl")]
            rng = random.Random(len(existing))
            items = ds.grow(existing, read("episodes.jsonl"), x.size, rng)
            save_items("grown_items.jsonl", items)
            print(f"round {r + 1}: dataset now {len(read('grown_items.jsonl'))} grown items", flush=True)
            run(items, x.models, "grow", x.workers)
    report()


if __name__ == "__main__":
    main()
