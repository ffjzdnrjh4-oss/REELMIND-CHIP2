#!/usr/bin/env python3
"""EXP-013 analysis (pre-registered in config.json)."""
import json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CFG = json.load(open(os.path.join(HERE, "config.json")))
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))][1:]
T, DUR = CFG["transforms"], CFG["durations_s"]; out = {"cells": {}, "tests": {}}
for tn in T:
    out["cells"][tn] = {}
    for d in DUR:
        m = [r for r in rows if r["kind"] == "marked" and r["transform"] == tn and r["dur"] == d]
        out["cells"][tn][str(d)] = {"exact": f"{sum(r['exact'] for r in m)}/{len(m)}", "ber": round(float(np.mean([r['ber'] for r in m])), 3), "mean_abs_z": round(float(np.mean([r['mean_abs_z'] for r in m])), 2)}
k = lambda tn, d: int(out["cells"][tn][str(d)]["exact"].split("/")[0])
out["tests"]["H_D1"] = {"720w_400k_3s": k("abr_720w_400k", 3), "720w_400k_12s": k("abr_720w_400k", 12), "supported": bool(k("abr_720w_400k", 12) >= 6 and k("abr_720w_400k", 12) - k("abr_720w_400k", 3) >= 4)}
z = lambda tn, d: out["cells"][tn][str(d)]["mean_abs_z"]
out["tests"]["H_D2_z_ratio_12s_over_3s"] = {tn: round(z(tn, 12) / z(tn, 3), 2) for tn in T}
for kind in ("control_unmarked", "sham_wrong_key"):
    s = [r for r in rows if r["kind"] == kind]; out["tests"][kind] = {"decodes": len(s), "false_detections": int(sum(r["detected"] for r in s))}
q = {}
for d in DUR:
    s = [r for r in rows if r["kind"] == "quality" and r["dur"] == d]; q[str(d)] = {"ssim_y": round(float(np.mean([r["ssim_y_export"] for r in s])), 4), "size": round(float(np.mean([r["size_ratio"] for r in s])), 3)}
out["quality"] = q
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
L = ["| transform | " + " | ".join(f"{d} s" for d in DUR) + " |", "|---|" + "---|" * len(DUR)]
for tn in T: L.append(f"| {tn} | " + " | ".join(f"{out['cells'][tn][str(d)]['exact']} (BER {out['cells'][tn][str(d)]['ber']}, z {out['cells'][tn][str(d)]['mean_abs_z']})" for d in DUR) + " |")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L)); print(json.dumps(out["tests"], indent=1))
