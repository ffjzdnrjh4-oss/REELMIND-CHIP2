#!/usr/bin/env python3
"""EXP-024 analysis (pre-registered in config.json)."""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CFG = json.load(open(os.path.join(HERE, "config.json"))); D = CFG["design"]
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))][1:]
out = {"cells": {}, "snr": {}, "tests": {}}
for sdb in D["strength_db"]:
    q = [r for r in rows if r["kind"] == "marked" and r["strength_db"] == sdb and r["transform"] == "none"]
    out["snr"][str(sdb)] = round(float(np.mean([r["snr_db"] for r in q])), 2)
    out["cells"][str(sdb)] = {}
    for tn in D["transforms"]:
        m = [r for r in rows if r["kind"] == "marked" and r["strength_db"] == sdb and r["transform"] == tn]
        out["cells"][str(sdb)][tn] = f"{sum(r['exact'] for r in m)}/{len(m)}"
k = lambda s, t: int(out["cells"][str(s)][t].split("/")[0])
out["tests"]["H_A1"] = {t: k(-30, t) for t in ("none", "aac_48k", "mp3_128k")}
out["tests"]["H_A1"]["supported"] = bool(all(v >= 8 for v in out["tests"]["H_A1"].values()))
ok = [s for s in D["strength_db"] if all(k(s, t) >= 8 for t in D["transforms"])]
out["tests"]["H_A2_lowest_strength_ok_on_all"] = min(ok) if ok else None
out["tests"]["H_A2_snr_at_that_strength"] = out["snr"][str(min(ok))] if ok else None
for kind in ("control_unmarked", "sham_wrong_key"):
    s = [r for r in rows if r["kind"] == kind]; out["tests"][kind] = {"decodes": len(s), "false_detections": int(sum(r["detected"] for r in s))}
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
T = D["transforms"]; L = ["| strength | SNR dB | " + " | ".join(T) + " |", "|" + "---|" * (2 + len(T))]
for s in D["strength_db"]: L.append(f"| {s} dB | {out['snr'][str(s)]} | " + " | ".join(out["cells"][str(s)][t] for t in T) + " |")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L)); print(json.dumps(out["tests"], indent=1))
