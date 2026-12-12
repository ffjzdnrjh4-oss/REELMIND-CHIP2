#!/usr/bin/env python3
"""EXP-022: offline identification test on the signatures stored by EXP-008 (no new video processing)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import numpy as np
from reelmind_chip.registry import Registry
CFG = json.load(open(os.path.join(HERE, "config.json")))
seg = json.load(open(os.path.join(ROOT, "experiments", "EXP-008-signature", "results.json")))["segments"]
refs = {1000 + s["i"]: np.array(s["ref"], dtype=np.uint8) for s in seg}
full = Registry()
for i, v in refs.items(): full.add(i, v)
rows = []
for s in seg:
    sid = 1000 + s["i"]
    loo = Registry()
    for i, v in refs.items():
        if i != sid: loo.add(i, v)
    for tn, sig in s["vt"].items():
        for k in (0, 1, 2):
            q = np.array(sig, dtype=np.uint8)[k:]
            a, b = full.match(q, max_offset=2), loo.match(q, max_offset=2)
            rows.append({"seg": sid, "transform": tn, "k": k, "closed_id": a["id"], "closed_dist": a["distance"], "closed_margin": a["margin"], "closed_ok": a["id"] == sid,
                         "open_accepted": b["accepted"], "open_dist": b["distance"]})
n = len(rows); c = sum(r["closed_ok"] for r in rows); o = sum(not r["open_accepted"] for r in rows)
fails = [(r["seg"], r["transform"], r["k"]) for r in rows if not r["closed_ok"]]
ofail = [(r["seg"], r["transform"], r["k"], r["open_dist"]) for r in rows if r["open_accepted"]]
good = [r["closed_dist"] for r in rows if r["closed_ok"]]; mar = [r["closed_margin"] for r in rows if r["closed_ok"]]
out = {"queries": n, "H_R1": {"correct": c, "rate": round(c / n, 4), "supported": c / n >= 0.95}, "H_R2": {"rejected": o, "rate": round(o / n, 4), "supported": o / n >= 0.95},
       "H_R3": {"correct_dist_mean": round(float(np.mean(good)), 4), "correct_dist_max": round(float(np.max(good)), 4), "margin_min": round(float(np.min(mar)), 4), "margin_mean": round(float(np.mean(mar)), 4),
                "closed_failures": fails[:30], "open_false_accepts": ofail[:30], "open_dist_min": round(min(r["open_dist"] for r in rows), 4)}}
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1); print(json.dumps(out, indent=1))
