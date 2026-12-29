"""Finds the source frames of every test move by exact match of its object poses in the dataset's own pose file.
Writes data/hocap/frames.json. usage: match.py"""
import json
from pathlib import Path
import numpy as np

H = Path(__file__).resolve().parents[2] / "data/hocap"


def main():
    metas = json.loads((H / "metas.json").read_text())
    z = np.load(H / "moves.npz", allow_pickle=False)
    test = {r["move"] for r in json.loads((Path(__file__).parent / "test_ai.json").read_text())["rows"]}
    out = {}
    for m in json.loads((H / "moves.json").read_text()):
        if m["key"] not in test:
            continue
        meta = metas[m["recording"]]
        world = np.load(H / "x/poses" / m["recording"] / "poses_o.npy", allow_pickle=False)[meta["object_ids"].index(m["object"])]
        seq = z[m["key"] + "_obj"]
        n = len(seq)
        hits = [t for t in np.flatnonzero((world == seq[0]).all(1)) if t + n <= len(world) and (world[t:t + n] == seq).all()]
        assert len(hits) == 1, (m["key"], len(hits))
        out[m["key"]] = {"recording": m["recording"], "first": int(hits[0]), "n": n, "object": m["object"]}
    (H / "frames.json").write_text(json.dumps(out, indent=1))
    print(len(out), "moves matched exactly and uniquely;", sum(v["n"] for v in out.values()), "frames at 30 per second")


if __name__ == "__main__":
    main()
