#!/usr/bin/env python3
"""EXP-004 analysis (pre-registered in config.json)."""
import json, math, os
from collections import defaultdict
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CFG = json.load(open(os.path.join(HERE, "config.json")))
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))][1:]
T = CFG["transforms"]; conds = [(c["floor"], c["alpha"]) for c in CFG["conditions"]]


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)


def boot(x, n=5000, seed=7):
    x = np.asarray(x, float); rng = np.random.default_rng(seed); m = [rng.choice(x, len(x)).mean() for _ in range(n)]
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


out = {"conditions": {}, "tests": {}, "controls": {}}
for fl, al in conds:
    q = [r for r in rows if r["kind"] == "quality" and r["floor"] == fl and r["alpha"] == al]
    ent = {"psnr_y": round(float(np.mean([r["psnr_y_export"] for r in q])), 2), "ssim_y": round(float(np.mean([r["ssim_y_export"] for r in q])), 4), "size": round(float(np.mean([r["size_ratio"] for r in q])), 3), "exact": {}}
    for tn in T:
        rr = [r for r in rows if r["kind"] == "marked" and r["floor"] == fl and r["alpha"] == al and r["transform"] == tn]
        ent["exact"][tn] = f"{sum(r['exact'] for r in rr)}/{len(rr)}"
    out["conditions"][f"floor{fl}|a{al}"] = ent
sz = {(r["seg"], r["trial"], r["floor"], r["alpha"]): r["size_ratio"] for r in rows if r["kind"] == "quality"}
d = [sz[(s, t, 0.0, 8)] - sz[(s, t, 0.35, 8)] for (s, t, f, a) in sz if f == 0.35 and a == 8]
lo, hi = boot(d); out["tests"]["H_M1"] = {"mean_dsize": round(float(np.mean(d)), 4), "ci": [round(lo, 4), round(hi, 4)], "supported": bool(hi < -0.05)}
ex = lambda f, a, tn: sum(r["exact"] for r in rows if r["kind"] == "marked" and r["floor"] == f and r["alpha"] == a and r["transform"] == tn)
out["tests"]["H_M2"] = {tn: {"floor0.0": ex(0.0, 8, tn), "floor0.35": ex(0.35, 8, tn)} for tn in ("x264_crf33", "scale75_crf28")}
out["tests"]["H_M2"]["supported"] = all(v["floor0.0"] >= v["floor0.35"] - 2 for k, v in out["tests"]["H_M2"].items() if k != "supported")
nd = []
for c in conds:
    k = f"floor{c[0]}|a{c[1]}"; e = out["conditions"][k]; ek = lambda cc, tn: int(out["conditions"][f"floor{cc[0]}|a{cc[1]}"]["exact"][tn].split("/")[0])
    dom = any(o != c and out["conditions"][f"floor{o[0]}|a{o[1]}"]["size"] < e["size"] and all(ek(o, t) >= ek(c, t) for t in ("x264_crf33", "scale75_crf28")) for o in conds)
    if not dom: nd.append(k)
out["tests"]["H_M3_non_dominated"] = nd
for kind in ("control_unmarked", "sham_wrong_key"):
    sel = [r for r in rows if r["kind"] == kind]; k = sum(r["detected"] for r in sel)
    out["controls"][kind] = {"decodes": len(sel), "false_detections": k, "wilson_upper": round(wilson(k, len(sel))[1], 4)}
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
L = ["| floor | alpha | export PSNR_Y | SSIM_Y | size× | " + " | ".join(T) + " |", "|" + "---|" * (5 + len(T))]
for (fl, al) in conds:
    e = out["conditions"][f"floor{fl}|a{al}"]; L.append(f"| {fl} | {al} | {e['psnr_y']} | {e['ssim_y']} | {e['size']} | " + " | ".join(e["exact"][t] for t in T) + " |")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L)); print(json.dumps({"tests": out["tests"], "controls": out["controls"]}, indent=1))
