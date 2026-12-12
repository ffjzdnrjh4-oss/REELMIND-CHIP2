#!/usr/bin/env python3
"""EXP-014 analysis (pre-registered in config.json)."""
import json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CFG = json.load(open(os.path.join(HERE, "config.json")))
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))][1:]
T, DUR = CFG["transforms"], CFG["durations_s"]; CO = CFG["conditions"]; out = {"cells": {}, "tests": {}, "quality": {}}
for cd in CO:
    al = cd["alpha"]; out["cells"][str(al)] = {}
    for tn in T:
        m = [r for r in rows if r["kind"] == "marked" and r["transform"] == tn and r["alpha"] == al]
        out["cells"][str(al)][tn] = {"exact": f"{sum(r['exact'] for r in m)}/{len(m)}", "ber": round(float(np.mean([r['ber'] for r in m])), 3), "mean_abs_z": round(float(np.mean([r['mean_abs_z'] for r in m])), 2)}
    s = [r for r in rows if r["kind"] == "quality" and r["alpha"] == al]
    out["quality"][str(al)] = {"psnr_y": round(float(np.mean([r["psnr_y_export"] for r in s])), 2), "ssim_y": round(float(np.mean([r["ssim_y_export"] for r in s])), 4), "size": round(float(np.mean([r["size_ratio"] for r in s])), 3)}
k = lambda al, tn: int(out["cells"][str(al)][tn]["exact"].split("/")[0])
out["tests"]["H_E1"] = {"a6_720w_800k": k(6, "abr_720w_800k"), "a6_720w_400k": k(6, "abr_720w_400k"), "supported": bool(k(6, "abr_720w_800k") >= 7 and k(6, "abr_720w_400k") >= 6)}
out["tests"]["H_E2"] = {"a4_720w_400k": k(4, "abr_720w_400k"), "supported": bool(k(4, "abr_720w_400k") <= 4)}
for kind in ("control_unmarked", "sham_wrong_key"):
    s = [r for r in rows if r["kind"] == kind]; out["tests"][kind] = {"decodes": len(s), "false_detections": int(sum(r["detected"] for r in s))}
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
L = ["| alpha | PSNR_Y | SSIM_Y | size× | " + " | ".join(T) + " |", "|" + "---|" * (4 + len(T))]
for cd in CO:
    al = str(cd["alpha"]); q = out["quality"][al]; L.append(f"| {al} | {q['psnr_y']} | {q['ssim_y']} | {q['size']} | " + " | ".join(f"{out['cells'][al][t]['exact']} (BER {out['cells'][al][t]['ber']}, z {out['cells'][al][t]['mean_abs_z']})" for t in T) + " |")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L)); print(json.dumps(out["tests"], indent=1))
