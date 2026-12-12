#!/usr/bin/env python3
"""EXP-010 analysis (pre-registered in config.json)."""
import json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CFG = json.load(open(os.path.join(HERE, "config.json")))
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))][1:]
T = CFG["transforms"]; out = {"cells": {}, "tests": {}}


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)


for cd in CFG["conditions"]:
    key = f"a{cd['alpha']}|f{cd['floor']}"; q = [r for r in rows if r["kind"] == "quality" and r["alpha"] == cd["alpha"] and r["floor"] == cd["floor"]]
    ent = {"psnr_y": round(float(np.mean([r["psnr_y_export"] for r in q])), 2), "ssim_y": round(float(np.mean([r["ssim_y_export"] for r in q])), 4), "size": round(float(np.mean([r["size_ratio"] for r in q])), 3), "exact": {}, "ber": {}}
    for tn in T:
        m = [r for r in rows if r["kind"] == "marked" and r["alpha"] == cd["alpha"] and r["floor"] == cd["floor"] and r["transform"] == tn]
        ent["exact"][tn] = f"{sum(r['exact'] for r in m)}/{len(m)}"; ent["ber"][tn] = round(float(np.mean([r["ber"] for r in m])), 3)
    out["cells"][key] = ent
k = lambda tn, a="a8|f0.05": int(out["cells"][a]["exact"][tn].split("/")[0])
out["tests"]["H_S1"] = bool(k("scale_360w_crf15") <= 2 and k("abr_720w_400k") >= 6)
out["tests"]["H_B1"] = bool(k("abr_360w_1500k") >= 6 and k("abr_720w_400k") <= 2)
out["tests"]["H_M1_mixed"] = bool(not out["tests"]["H_S1"] and not out["tests"]["H_B1"])
for kind in ("control_unmarked", "sham_wrong_key"):
    s = [r for r in rows if r["kind"] == kind]; n = sum(r["detected"] for r in s); out["tests"][kind] = {"decodes": len(s), "false_detections": n, "wilson_upper": round(wilson(n, len(s))[1], 4)}
sz = {}
for r in rows:
    if r["kind"] == "transform_size": sz.setdefault(r["transform"], []).append(r["bytes"])
out["tests"]["mean_delivered_bytes_per_3s"] = {t: int(np.mean(v)) for t, v in sz.items()}
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
L = ["| alpha | floor | PSNR_Y | SSIM_Y | size× | " + " | ".join(T) + " |", "|" + "---|" * (5 + len(T))]
for cd in CFG["conditions"]:
    e = out["cells"][f"a{cd['alpha']}|f{cd['floor']}"]; L.append(f"| {cd['alpha']} | {cd['floor']} | {e['psnr_y']} | {e['ssim_y']} | {e['size']} | " + " | ".join(f"{e['exact'][t]} (BER {e['ber'][t]})" for t in T) + " |")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L)); print(json.dumps(out["tests"], indent=1))
