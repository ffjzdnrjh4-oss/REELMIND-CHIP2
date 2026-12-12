#!/usr/bin/env python3
"""EXP-021 analysis (pre-registered in config.json)."""
import json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CFG = json.load(open(os.path.join(HERE, "config.json")))
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))][1:]
import sys
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
from reelmind_chip.spec import BANDS
QJ = [[16, 11, 10, 16, 24, 40, 51, 61], [12, 12, 14, 19, 26, 58, 60, 55], [14, 13, 16, 24, 40, 57, 69, 56], [14, 17, 22, 29, 51, 87, 80, 62],
      [18, 22, 37, 56, 68, 109, 103, 77], [24, 35, 55, 64, 81, 104, 113, 92], [49, 64, 78, 87, 103, 121, 120, 101], [72, 92, 95, 98, 112, 100, 103, 99]]


def vis(cd):
    return float(np.sqrt(sum((cd["alpha"] / QJ[u][v]) ** 2 for u, v in BANDS[cd["band"]][: cd["n_pos"]])))


V0 = float(np.sqrt(sum((8.0 / QJ[u][v]) ** 2 for u, v in BANDS["mid"][:10])))
T, CO = CFG["transforms"], CFG["conditions"]; out = {"cells": {}, "tests": {}, "quality": {}, "pooled": {}}
lab = lambda cd: f"{cd['band']}-n{cd['n_pos']}-a{cd['alpha']}"
for cd in CO:
    n = lab(cd); out["cells"][n] = {}
    for tn in T:
        m = [r for r in rows if r["kind"] == "marked" and r["transform"] == tn and r["band"] == cd["band"] and r["n_pos"] == cd["n_pos"] and r["alpha"] == cd["alpha"]]
        out["cells"][n][tn] = {"exact": f"{sum(r['exact'] for r in m)}/{len(m)}", "mean_abs_z": round(float(np.mean([r['mean_abs_z'] for r in m])), 2)}
    s = [r for r in rows if r["kind"] == "quality" and r["band"] == cd["band"] and r["n_pos"] == cd["n_pos"] and r["alpha"] == cd["alpha"]]
    pooled = sum(int(out["cells"][n][t]["exact"].split("/")[0]) for t in T)
    out["quality"][n] = {"psnr_y": round(float(np.mean([r["psnr_y_export"] for r in s])), 2), "ssim_y": round(float(np.mean([r["ssim_y_export"] for r in s])), 4), "size": round(float(np.mean([r["size_ratio"] for r in s])), 3), "V_rel": round(vis(cd) / V0, 3), "pooled_exact": f"{pooled}/{6 * len(T)}"}
    out["pooled"][n] = pooled
out["pooled"] = {lab(cd): sum(int(out["cells"][lab(cd)][t]["exact"].split("/")[0]) for t in T) for cd in CO}
V = {lab(cd): out["quality"][lab(cd)]["V_rel"] for cd in CO}
def pool(n, v): return sum(int(out["cells"][lab(cd)][t]["exact"].split("/")[0]) for cd in CO if cd["n_pos"] == n and abs(vis(cd) / V0 - v) < 0.02 for t in T)
out["tests"]["H_V1"] = {"n2": pool(2, 0.5), "n10": pool(10, 0.5), "supported": bool(pool(2, 0.5) - pool(10, 0.5) >= 4)}
out["tests"]["H_V2"] = {"n2_V0.35": pool(2, 0.35), "n10_V0.35": pool(10, 0.35), "supported": bool(pool(2, 0.35) >= 12)}
for kind in ("control_unmarked", "sham_wrong_key"):
    s = [r for r in rows if r["kind"] == kind]; out["tests"][kind] = {"decodes": len(s), "false_detections": int(sum(r["detected"] for r in s))}
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
L = ["| arm | alpha | PSNR_Y | SSIM_Y | size× | V_rel | pooled | " + " | ".join(T) + " |", "|" + "---|" * (7 + len(T))]
for cd in CO:
    n = lab(cd); q = out["quality"][n]; L.append(f"| {n} | {cd['alpha']} | {q['psnr_y']} | {q['ssim_y']} | {q['size']} | {q['V_rel']} | {q['pooled_exact']} | " + " | ".join(f"{out['cells'][n][t]['exact']} (z {out['cells'][n][t]['mean_abs_z']})" for t in T) + " |")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L)); print(json.dumps(out["tests"], indent=1))
