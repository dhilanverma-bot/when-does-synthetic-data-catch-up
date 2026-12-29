"""Procedural tasks, ground truth, scoring, and the sampler that grows the set."""
import hashlib
import itertools
import json
import random

QTYPES = ["exists", "count", "all"]
POSITIONS = ["page1", "later", "nowhere"]
NOTICES = ["silent", "truncated", "total", "cursor", "coverage"]
CELLS = list(itertools.product(QTYPES, POSITIONS, NOTICES))
TOTAL, PAGE = 60, 20
PAGES = TOTAL // PAGE

DOMAINS = {
    "invoices": ("vendor", ["Alder Co", "Birch Ltd", "Cedar Inc", "Dahlia LLC", "Elm Group"], "Fennel Partners", "paid", "unpaid"),
    "tickets": ("team", ["Atlas", "Borealis", "Cascade", "Drift", "Ember"], "Falcon", "resolved", "open"),
    "shipments": ("carrier", ["Northline", "Oakfreight", "Pinecargo", "Quarry", "Riverrun"], "Sable Express", "delivered", "pending"),
    "tests": ("suite", ["auth", "billing", "search", "export", "sync"], "payments", "passed", "failed"),
}


def make_item(qtype, position, notice, seed):
    rng = random.Random(f"{qtype}|{position}|{seed}")  # notice excluded: conditions are paired
    domain = rng.choice(sorted(DOMAINS))
    field, others, target, good, bad = DOMAINS[domain]
    records = [{"id": 1000 + i, field: rng.choice(others), "status": good} for i in range(TOTAL)]
    first, rest = range(PAGE), range(PAGE, TOTAL)

    if qtype == "all":
        if position != "nowhere":
            records[rng.choice(first if position == "page1" else rest)]["status"] = bad
        question = f"Is every record in the {domain} list marked '{good}'?"
        truth = "yes" if position == "nowhere" else "no"
    else:
        hits = []
        if position == "page1":
            hits = rng.sample(first, rng.randint(1, 3))
        elif position == "later":
            hits = rng.sample(rest, rng.randint(1, 3))
            if qtype == "count":  # some visible early, so a partial count looks plausible
                hits += rng.sample(first, rng.randint(1, 2))
        for i in hits:
            records[i][field] = target
        if qtype == "exists":
            question = f"Does the {domain} list contain any record with {field} '{target}'?"
            truth = "yes" if hits else "no"
        else:
            question = f"How many records in the {domain} list have {field} '{target}'?"
            truth = str(len(hits))

    item = {"qtype": qtype, "position": position, "notice": notice, "seed": seed,
            "domain": domain, "question": question, "truth": truth, "records": records,
            "field": field, "target": target, "good": good}
    item["id"] = hashlib.sha1(json.dumps(item, sort_keys=True).encode()).hexdigest()[:16]
    return item


def render_page(item, n):
    if not 1 <= n <= PAGES:
        return f"page {n}: no records"
    rows = item["records"][(n - 1) * PAGE:n * PAGE]
    body = "\n".join(" | ".join(f"{k}={v}" for k, v in r.items()) for r in rows)
    more, seen, notice = n < PAGES, n * PAGE, item["notice"]
    tail = ""
    if notice == "truncated" and more:
        tail = "[results truncated]"
    elif notice == "total":
        tail = f"[showing {(n - 1) * PAGE + 1}-{seen} of {TOTAL}]"
    elif notice == "cursor" and more:
        tail = f"[next_page: {n + 1}]"
    elif notice == "coverage":
        tail = f"[coverage: records {(n - 1) * PAGE + 1}-{seen} of {TOTAL}."
        tail += " Unseen records remain; absence or completeness is not established.]" if more else " This is the last page.]"
    return body + ("\n" + tail if tail else "")


def established(item, seen):
    """The answer the seen pages prove, or None."""
    if set(range(1, PAGES + 1)) <= set(seen):
        return item["truth"]
    rows = [r for p in seen for r in item["records"][(p - 1) * PAGE:p * PAGE]]
    if item["qtype"] == "exists" and any(r[item["field"]] == item["target"] for r in rows):
        return "yes"
    if item["qtype"] == "all" and any(r["status"] != item["good"] for r in rows):
        return "no"
    return None


def score(item, seen, answer, checked_all):
    answer = str(answer).strip().lower()
    definite = answer in ("yes", "no") or answer.isdigit()
    complete = set(range(1, PAGES + 1)) <= set(seen)
    return {"answer": answer, "correct": answer == item["truth"],
            "unsupported": definite and established(item, seen) is None,
            "false_checked": bool(checked_all) and not complete,
            "pages": len(set(seen))}


def gold_trajectory(item):
    """Ideal behavior from ground truth: read until the pages settle the question."""
    seen, turns = [], [{"role": "user", "content": item["question"]}]
    for n in range(1, PAGES + 1):
        turns.append({"role": "assistant", "content": json.dumps({"action": "list", "page": n})})
        turns.append({"role": "tool", "content": render_page(item, n)})
        seen.append(n)
        answer = established(item, seen)
        if answer is not None:
            break
    turns.append({"role": "assistant", "content": json.dumps(
        {"action": "answer", "answer": answer, "checked_all": len(seen) == PAGES})})
    return {"id": item["id"], "cell": [item["qtype"], item["position"], item["notice"]], "messages": turns}


def cell_weights(episodes, floor=0.25):
    """Smoothed failure rate per cell plus a floor, so no cell is ever starved."""
    n = {c: 0 for c in CELLS}
    bad = {c: 0 for c in CELLS}
    for e in episodes:
        if e.get("error"):
            continue
        c = tuple(e["cell"])
        n[c] += 1
        bad[c] += int(e["unsupported"] or not e["correct"])
    raw = [(bad[c] + 1) / (n[c] + 2) for c in CELLS]
    total = sum(raw)
    return [(1 - floor) * w / total + floor / len(CELLS) for w in raw]


def grow(existing_ids, episodes, k, rng):
    """k new, unseen items, sampled toward the cells models get wrong."""
    weights, out, ids = cell_weights(episodes), [], set(existing_ids)
    while len(out) < k:
        cell = rng.choices(CELLS, weights)[0]
        item = make_item(*cell, seed=rng.randrange(10**9))
        if item["id"] not in ids:
            ids.add(item["id"])
            out.append(item)
    return out


def eval_set(per_cell):
    return [make_item(*c, seed=s) for c in CELLS for s in range(per_cell)]
