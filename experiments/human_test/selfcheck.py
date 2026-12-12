#!/usr/bin/env python3
"""Software self-test of analyze_human.py with SYNTHETIC responses. Validates arithmetic and verdict logic only. Not a result."""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze_human import analyse
rng = random.Random(3)
key = {"trials": [{"id": f"t{i}", "kind": "video2afc", "level": "strong", "marked_side": "left"} for i in range(60)] + [{"id": f"u{i}", "kind": "video2afc", "level": "weak", "marked_side": "right"} for i in range(60)] + [{"id": f"c{i}", "kind": "catch"} for i in range(20)]}
def resp(p_strong, p_weak):
    a = []
    for t in key["trials"]:
        if t["id"][0] == "t": a.append({"trial": t["id"], "choice": "left" if rng.random() < p_strong else "right"})
        elif t["id"][0] == "u": a.append({"trial": t["id"], "choice": "right" if rng.random() < p_weak else "left"})
        else: a.append({"trial": t["id"], "choice": "left" if rng.random() < 0.5 else "right"})
    return {"participant": "synthetic", "answers": a}
table, bias, catch = analyse(key, [resp(0.9, 0.5), resp(0.9, 0.5)])
d = {r["level"]: r["verdict"] for r in table}
assert d["strong"] == "DETECTED", d
assert d["weak"] in ("not detected (this setup)", "inconclusive"), d
print("selfcheck ok (synthetic):", d)
