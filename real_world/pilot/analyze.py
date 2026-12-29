"""Preregistered analysis of the pilot. usage: analyze.py"""
import json
from pathlib import Path
from math import comb
import numpy as np

HERE, H = Path(__file__).parent, Path(__file__).resolve().parents[2] / "data/hocap"


def mcnemar(a, b):
    n10, n01 = sum(x and not y for x, y in zip(a, b)), sum(y and not x for x, y in zip(a, b))
    n = n10 + n01
    return n10, n01, min(1.0, 2 * sum(comb(n, i) for i in range(min(n10, n01) + 1)) / 2 ** n) if n else 1.0


def main():
    arms = {a: {r["move"]: r for r in json.loads((HERE / f"test_{a}.json").read_text())["rows"]}
            for a in ["hand", "hand_assisted", "ai"]}
    info = {m["key"]: m for m in json.loads((H / "moves.json").read_text())}
    keys = sorted(arms["ai"], key=lambda k: int(k[1:]))
    strata = {"all": keys, "travel>=5cm": [k for k in keys if arms["ai"][k]["travel_m"] >= 0.05],
              "tall(h>=8cm)": [k for k in keys if info[k]["height"] >= 0.08], "flat(h<8cm)": [k for k in keys if info[k]["height"] < 0.08]}
    strata.update({s: [k for k in keys if arms["ai"][k]["subject"] == s] for s in sorted({arms["ai"][k]["subject"] for k in keys})})
    out = {}
    for name, ks in strata.items():
        row = {"n": len(ks)}
        for a in arms:
            row[a] = {"success": sum(arms[a][k]["success"] for k in ks), "lifted": sum(arms[a][k]["lifted"] for k in ks),
                      "median_goal_error_m": round(float(np.median([arms[a][k]["goal_error_m"] for k in ks])), 4) if ks else None}
        for a in ["hand", "hand_assisted"]:
            x, y, p = mcnemar([arms["ai"][k]["success"] for k in ks], [arms[a][k]["success"] for k in ks])
            row[f"ai_vs_{a}"] = {"ai_only": x, "other_only": y, "difference": round((x - y) / len(ks), 3) if ks else None, "p": float(f"{p:.2g}")}
        out[name] = row
    out["cost"] = {a: {"steps_per_attempt": round(float(np.mean([arms[a][k]["steps"] for k in keys]))),
                       "added_and_dwell_steps": round(float(np.mean([arms[a][k]["added"] + arms[a][k]["dwell"] for k in keys])))} for a in ["hand", "hand_assisted"]}
    out["cost"]["ai"] = {"steps_per_attempt": round(float(np.mean([arms["ai"][k]["steps"] for k in keys])))}
    (HERE / "results.json").write_text(json.dumps(out, indent=1))
    for k, v in out.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    main()
