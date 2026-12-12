#!/usr/bin/env python3
"""EXP-020 analysis (pre-registered in config.json)."""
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
lab = lambda cd: f"{cd['band']}-n{cd['n_pos']}"
for cd in CO:
    n = lab(cd); out["cells"][n] = {}
    for tn in T:
        m = [r for r in rows if r["kind"] == "marked" and r["transform"] == tn and r["band"] == cd["band"] and r["n_pos"] == cd["n_pos"]]
        out["cells"][n][tn] = {"exact": f"{sum(r['exact'] for r in m)}/{len(m)}", "mean_abs_z": round(float(np.mean([r['mean_abs_z'] for r in m])), 2)}
    s = [r for r in rows if r["kind"] == "quality" and r["band"] == cd["band"] and r["n_pos"] == cd["n_pos"]]
    pooled = sum(int(out["cells"][n][t]["exact"].split("/")[0]) for t in T)
    out["quality"][n] = {"psnr_y": round(float(np.mean([r["psnr_y_export"] for r in s])), 2), "ssim_y": round(float(np.mean([r["ssim_y_export"] for r in s])), 4), "size": round(float(np.mean([r["size_ratio"] for r in s])), 3), "V_rel": round(vis(cd) / V0, 3), "pooled_exact": f"{pooled}/{15 * len(T)}"}
    out["pooled"][n] = pooled
out["pooled"] = {lab(cd): sum(int(out["cells"][lab(cd)][t]["exact"].split("/")[0]) for t in T) for cd in CO}
bc = {}
for c in CFG["contents"]:
    for cd in CO:
        m = [r for r in rows if r["kind"] == "marked" and r["content"] == c and r["band"] == cd["band"] and r["n_pos"] == cd["n_pos"]]
        bc.setdefault(c, {})[lab(cd)] = f"{sum(r['exact'] for r in m)}/{len(m)}"
out["by_content"] = bc
better = [c for c, v in bc.items() if int(v["mid-n2"].split("/")[0]) > int(v["mid-n10"].split("/")[0])]
worse = [c for c, v in bc.items() if int(v["mid-n2"].split("/")[0]) < int(v["mid-n10"].split("/")[0])]
out["tests"]["H_C1"] = {"mid-n2": out["pooled"]["mid-n2"], "mid-n10": out["pooled"]["mid-n10"], "better_on": better, "worse_on": worse, "supported": bool(out["pooled"]["mid-n2"] >= out["pooled"]["mid-n10"] - 3 and len(better) >= 2)}
for kind in ("control_unmarked", "sham_wrong_key"):
    s = [r for r in rows if r["kind"] == kind]; out["tests"][kind] = {"decodes": len(s), "false_detections": int(sum(r["detected"] for r in s))}
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
L = ["| arm | alpha | PSNR_Y | SSIM_Y | size× | V_rel | pooled | " + " | ".join(T) + " |", "|" + "---|" * (7 + len(T))]
for cd in CO:
    n = lab(cd); q = out["quality"][n]; L.append(f"| {n} | {cd['alpha']} | {q['psnr_y']} | {q['ssim_y']} | {q['size']} | {q['V_rel']} | {q['pooled_exact']} | " + " | ".join(f"{out['cells'][n][t]['exact']} (z {out['cells'][n][t]['mean_abs_z']})" for t in T) + " |")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L)); print(json.dumps(out["tests"], indent=1))
