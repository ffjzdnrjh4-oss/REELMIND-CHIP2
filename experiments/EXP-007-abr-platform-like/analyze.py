#!/usr/bin/env python3
"""EXP-007 analysis (pre-registered in config.json)."""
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
for f in (0.05, 0.35):
    k = f"a8|f{f}"; out["tests"][f"H_R1_floor{f}"] = {t: out["cells"][k]["exact"][t] for t in ("abr_720w_1500k", "abr_540w_800k")}
    out["tests"][f"H_R1_floor{f}"]["supported"] = all(int(out["cells"][k]["exact"][t].split("/")[0]) >= 14 for t in ("abr_720w_1500k", "abr_540w_800k"))
for kind in ("control_unmarked", "sham_wrong_key"):
    s = [r for r in rows if r["kind"] == kind]; k = sum(r["detected"] for r in s); out["tests"][kind] = {"decodes": len(s), "false_detections": k, "wilson_upper": round(wilson(k, len(s))[1], 4)}
sz = {}
for r in rows:
    if r["kind"] == "transform_size": sz.setdefault(r["transform"], []).append(r["bytes"])
out["tests"]["mean_delivered_bytes_per_3s"] = {t: int(np.mean(v)) for t, v in sz.items()}
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
L = ["| alpha | floor | PSNR_Y | SSIM_Y | size× | " + " | ".join(T) + " |", "|" + "---|" * (5 + len(T))]
for cd in CFG["conditions"]:
    e = out["cells"][f"a{cd['alpha']}|f{cd['floor']}"]; L.append(f"| {cd['alpha']} | {cd['floor']} | {e['psnr_y']} | {e['ssim_y']} | {e['size']} | " + " | ".join(f"{e['exact'][t]} (BER {e['ber'][t]})" for t in T) + " |")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L)); print(json.dumps(out["tests"], indent=1))
