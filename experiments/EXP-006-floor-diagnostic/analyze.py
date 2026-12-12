#!/usr/bin/env python3
"""EXP-006 analysis (pre-registered in config.json)."""
import json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CFG = json.load(open(os.path.join(HERE, "config.json")))
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))][1:]
out = {"cells": {}, "tests": {}}
for c in CFG["contents_used"]:
    for fl in CFG["floors"]:
        m = [r for r in rows if r["kind"] == "marked" and r["content"] == c and r["floor"] == fl]; q = [r for r in rows if r["kind"] == "quality" and r["content"] == c and r["floor"] == fl]
        per = {t: f"{sum(r['exact'] for r in m if r['transform'] == t)}/{sum(1 for r in m if r['transform'] == t)}" for t in CFG["transforms"]}
        out["cells"][f"{c}|floor{fl}"] = {"exact": f"{sum(r['exact'] for r in m)}/{len(m)}", "per_transform": per, "psnr_y": round(float(np.mean([r["psnr_y_export"] for r in q])), 2), "ssim_y": round(float(np.mean([r["ssim_y_export"] for r in q])), 4), "size": round(float(np.mean([r["size_ratio"] for r in q])), 3)}
k = lambda c, f: int(out["cells"][f"{c}|floor{f}"]["exact"].split("/")[0])
out["tests"]["H_D1"] = {"gradients_floor0.35": out["cells"]["gradients|floor0.35"]["exact"], "supported": k("gradients", 0.35) >= 11}
out["tests"]["H_D2"] = {f: out["cells"][f"gradients|floor{f}"]["exact"] for f in CFG["floors"]}
out["tests"]["H_D4"] = {f: out["cells"][f"testsrc2|floor{f}"]["per_transform"]["x264_crf36"] for f in CFG["floors"]}
sh = [r for r in rows if r["kind"] == "sham_wrong_key"]; out["tests"]["controls"] = {"wrong_key_decodes": len(sh), "false_detections": sum(r["detected"] for r in sh)}
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
L = ["| content | floor | exact /12 | per transform | PSNR_Y | SSIM_Y | size× |", "|---|---|---|---|---|---|---|"]
for c in CFG["contents_used"]:
    for fl in CFG["floors"]:
        e = out["cells"][f"{c}|floor{fl}"]; L.append(f"| {c} | {fl} | {e['exact']} | " + ", ".join(f"{t}:{v}" for t, v in e["per_transform"].items()) + f" | {e['psnr_y']} | {e['ssim_y']} | {e['size']} |")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L)); print(json.dumps(out["tests"], indent=1))
