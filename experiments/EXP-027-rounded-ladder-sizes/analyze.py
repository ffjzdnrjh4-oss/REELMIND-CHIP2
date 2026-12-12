#!/usr/bin/env python3
"""EXP-027 analysis (pre-registered in config.json)."""
import json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CFG = json.load(open(os.path.join(HERE, "config.json")))
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))][1:]
T, CO = CFG["transforms"], CFG["conditions"]; out = {"cells": {}, "tests": {}, "quality": {}}
for cd in CO:
    n = str(cd["n_pos"]); out["cells"][n] = {}
    for tn in T:
        m = [r for r in rows if r["kind"] == "marked" and r["transform"] == tn and r["n_pos"] == cd["n_pos"]]
        out["cells"][n][tn] = {"exact": f"{sum(r['exact'] for r in m)}/{len(m)}", "ber": round(float(np.mean([r['ber'] for r in m])), 3), "mean_abs_z": round(float(np.mean([r['mean_abs_z'] for r in m])), 2)}
    s = [r for r in rows if r["kind"] == "quality" and r["n_pos"] == cd["n_pos"]]
    out["quality"][n] = {"psnr_y": round(float(np.mean([r["psnr_y_export"] for r in s])), 2), "ssim_y": round(float(np.mean([r["ssim_y_export"] for r in s])), 4), "size": round(float(np.mean([r["size_ratio"] for r in s])), 3)}
k = lambda tn: int(out["cells"]["10"][tn]["exact"].split("/")[0])
out["tests"]["H_G1"] = {"480x854": k("scale_480x854_crf23"), "352x626": k("scale_352x626_crf23"), "supported": bool(k("scale_480x854_crf23") >= 7 and k("scale_352x626_crf23") >= 7)}
out["tests"]["H_G2"] = {"720x1280": k("scale_720x1280_crf23"), "supported": bool(k("scale_720x1280_crf23") >= 7)}
out["tests"]["H_G3"] = {"480x850": k("scale_480x850_crf23"), "supported": bool(k("scale_480x850_crf23") <= 2)}
for kind in ("control_unmarked", "sham_wrong_key"):
    s = [r for r in rows if r["kind"] == kind]; out["tests"][kind] = {"decodes": len(s), "false_detections": int(sum(r["detected"] for r in s))}
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
L = ["| n_pos | alpha | PSNR_Y | SSIM_Y | size× | " + " | ".join(T) + " |", "|" + "---|" * (5 + len(T))]
for cd in CO:
    n = str(cd["n_pos"]); q = out["quality"][n]; L.append(f"| {n} | {cd['alpha']} | {q['psnr_y']} | {q['ssim_y']} | {q['size']} | " + " | ".join(f"{out['cells'][n][t]['exact']} (BER {out['cells'][n][t]['ber']}, z {out['cells'][n][t]['mean_abs_z']})" for t in T) + " |")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L)); print(json.dumps(out["tests"], indent=1))
