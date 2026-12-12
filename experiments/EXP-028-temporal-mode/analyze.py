#!/usr/bin/env python3
"""EXP-028 analysis (pre-registered in config.json)."""
import json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CFG = json.load(open(os.path.join(HERE, "config.json")))
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))][1:]
T, CO = CFG["transforms"], CFG["conditions"]; out = {"cells": {}, "tests": {}, "quality": {}}
for cd in CO:
    n = cd["temporal"]; out["cells"][n] = {}
    for tn in T:
        m = [r for r in rows if r["kind"] == "marked" and r["transform"] == tn and r["temporal"] == n]
        out["cells"][n][tn] = {"exact": f"{sum(r['exact'] for r in m)}/{len(m)}", "ber": round(float(np.mean([r['ber'] for r in m])), 3), "mean_abs_z": round(float(np.mean([r['mean_abs_z'] for r in m])), 2)}
    s = [r for r in rows if r["kind"] == "quality" and r["temporal"] == n]
    out["quality"][n] = {"psnr_y": round(float(np.mean([r["psnr_y_export"] for r in s])), 2), "ssim_y": round(float(np.mean([r["ssim_y_export"] for r in s])), 4), "size": round(float(np.mean([r["size_ratio"] for r in s])), 3)}
k = lambda n, tn: int(out["cells"][n][tn]["exact"].split("/")[0])
non = ("abr_720w_400k", "abr_540w_400k", "x264_crf36")
out["tests"]["H_T1"] = {"pn": sum(k("pn", t) for t in non), "static": sum(k("static", t) for t in non), "supported": bool(sum(k("pn", t) for t in non) <= sum(k("static", t) for t in non) + 2)}
out["tests"]["H_T2"] = {"pn_fps24": k("pn", "fps24_crf28"), "static_fps24": k("static", "fps24_crf28"), "supported": bool(k("pn", "fps24_crf28") <= 2 and k("static", "fps24_crf28") >= 7)}
for kind in ("control_unmarked", "sham_wrong_key"):
    s = [r for r in rows if r["kind"] == kind]; out["tests"][kind] = {"decodes": len(s), "false_detections": int(sum(r["detected"] for r in s))}
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
L = ["| temporal | PSNR_Y | SSIM_Y | size× | " + " | ".join(T) + " |", "|" + "---|" * (4 + len(T))]
for cd in CO:
    n = cd["temporal"]; q = out["quality"][n]; L.append(f"| {n} | {q['psnr_y']} | {q['ssim_y']} | {q['size']} | " + " | ".join(f"{out['cells'][n][t]['exact']} (BER {out['cells'][n][t]['ber']}, z {out['cells'][n][t]['mean_abs_z']})" for t in T) + " |")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L)); print(json.dumps(out["tests"], indent=1))
