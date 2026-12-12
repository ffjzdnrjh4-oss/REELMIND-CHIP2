#!/usr/bin/env python3
"""EXP-003 analysis (pre-registered hypotheses in config.json)."""
import json, math, os
from collections import defaultdict
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CFG = json.load(open(os.path.join(HERE, "config.json")))
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))][1:]


def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"),) * 2
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)


def mcnemar(b, c):
    n = b + c
    if n == 0: return 1.0
    k = min(b, c); p = sum(math.comb(n, i) for i in range(0, k + 1)) / 2 ** n
    return min(1.0, 2 * p)


def boot(x, n=5000, seed=7):
    x = np.asarray(x, float); rng = np.random.default_rng(seed)
    m = [rng.choice(x, len(x)).mean() for _ in range(n)]; return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


M = [r for r in rows if r["kind"] == "marked" and r["decoder_mode"] == r["mode"]]       # decode each file with its own mode
idx = {}
for r in M: idx[(r["seg"], r["trial"], r["strength"], r["transform"], r["mode"], r["weighting"])] = r
out = {"cells": {}, "tests": {}, "controls": {}, "quality": {}}
T = CFG["transforms"]
for st in CFG["ss"]["strengths"]:
    for tn in T:
        for mode in CFG["modes"]:
            for w in CFG["weightings"]:
                rr = [r for r in M if r["strength"] == st and r["transform"] == tn and r["mode"] == mode and r["weighting"] == w]
                k = sum(r["exact"] for r in rr); lo, hi = wilson(k, len(rr))
                out["cells"][f"a{st}|{tn}|{mode}|{w}"] = {"exact": f"{k}/{len(rr)}", "wilson": [round(lo, 2), round(hi, 2)], "mean_ber": round(float(np.mean([r["ber"] for r in rr])), 4)}
# H_F1
for st in (4, 5, 6):
    b = c = 0
    for key, r in idx.items():
        seg, tr, s, tn, mode, w = key
        if s == st and tn in ("x264_crf33", "scale75_crf28") and mode == "fec" and w == "none":
            o = idx[(seg, tr, s, tn, "raw", "none")]; b += r["exact"] and not o["exact"]; c += o["exact"] and not r["exact"]
    out["tests"][f"H_F1_a{st}"] = {"fec_only_exact_b": b, "raw_only_exact_c": c, "mcnemar_p": round(mcnemar(b, c), 5), "supported": bool(st == 5 and b > c and mcnemar(b, c) < 0.05) if st == 5 else None}
# H_W1
for st in (5, 6):
    d = [idx[k[:5] + ("inv_e",)]["ber"] - r["ber"] for k, r in idx.items() if k[2] == st and k[4] == "raw" and k[5] == "none"]
    lo, hi = boot(d); out["tests"][f"H_W1_a{st}"] = {"n": len(d), "mean_dBER": round(float(np.mean(d)), 4), "ci": [round(lo, 4), round(hi, 4)], "supported": bool(hi < 0)}
# combined vs baseline
for st in CFG["ss"]["strengths"]:
    for tn in T:
        pairs = [(idx[(s, t, a, n, "fec", "inv_e")]["exact"], idx[(s, t, a, n, "raw", "none")]["exact"]) for (s, t, a, n, m, w) in idx if a == st and n == tn and m == "raw" and w == "none"]
        out["tests"][f"combined_vs_baseline_a{st}_{tn}"] = {"fec+inv_e exact": sum(p[0] for p in pairs), "raw+none exact": sum(p[1] for p in pairs), "n": len(pairs)}
# controls
for kind, sel in (("control_unmarked", [r for r in rows if r["kind"] == "control_unmarked"]), ("sham_wrong_key", [r for r in rows if r["kind"] == "sham_wrong_key"])):
    byv = defaultdict(list)
    for r in sel: byv[(r["decoder_mode"], r["weighting"])].append(r)
    out["controls"][kind] = {f"{m}|{w}": {"decodes": len(v), "false_detections": sum(r["detected"] for r in v), "wilson_upper": round(wilson(sum(r["detected"] for r in v), len(v))[1], 4)} for (m, w), v in byv.items()}
# quality per mode
for mode in CFG["modes"]:
    for st in CFG["ss"]["strengths"]:
        q = [r for r in rows if r["kind"] == "quality" and r["mode"] == mode and r["strength"] == st]
        out["quality"][f"{mode}|a{st}"] = {"psnr_y": round(float(np.mean([r["psnr_y_export"] for r in q])), 2), "ssim_y": round(float(np.mean([r["ssim_y_export"] for r in q])), 4), "size": round(float(np.mean([r["size_ratio"] for r in q])), 3)}
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
L = ["| alpha | transform | raw+none | raw+inv_e | fec+none | fec+inv_e |", "|---|---|---|---|---|---|"]
for st in CFG["ss"]["strengths"]:
    for tn in T:
        L.append(f"| {st} | {tn} | " + " | ".join(out["cells"][f"a{st}|{tn}|{m}|{w}"]["exact"] + f" (BER {out['cells'][f'a{st}|{tn}|{m}|{w}']['mean_ber']})" for m in CFG["modes"] for w in CFG["weightings"]) + " |")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L)); print(json.dumps({k: out[k] for k in ("tests", "controls", "quality")}, indent=1))
