#!/usr/bin/env python3
"""EXP-002 analysis. usage: python3 analyze.py dev | test.  Implements config.json's selection rule and hypotheses."""
import json, math, os, sys
from collections import defaultdict
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, "config.json")))
TS = CFG["transforms"]


def load(name):
    rows = [json.loads(l) for l in open(os.path.join(HERE, f"results-{name}.jsonl"))]
    return rows[0], rows[1:]


def wilson(k, n, z=1.96):
    if n == 0: return (float("nan"),) * 2
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def boot(x, n=2000, seed=7):
    x = np.asarray(x, float); rng = np.random.default_rng(seed)
    m = [rng.choice(x, len(x)).mean() for _ in range(n)]
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def cells(rows, kind="marked"):
    c = defaultdict(list)
    for r in rows:
        if r["kind"] == kind: c[(r["method"], float(r["strength"]), r["transform"])].append(r)
    return c


def dev():
    _, rows = load("dev"); c = cells(rows); sel = {}; table = []
    for m, cfg in CFG["methods"].items():
        sel[m] = None
        for st in cfg["dev_grid_strength"]:
            line = {"method": m, "strength": st}
            for t in TS:
                rr = c[(m, float(st), t)]; line[t] = f"{sum(x['exact'] for x in rr)}/{len(rr)}"
            table.append(line)
            ok = all(c[(m, float(st), t)] and all(x["exact"] for x in c[(m, float(st), t)]) for t in CFG["target_set"])
            if ok and sel[m] is None: sel[m] = st
    json.dump({"grid": table, "selected": sel, "rule": CFG["selection_rule"]}, open(os.path.join(HERE, "dev-selection.json"), "w"), indent=1)
    for l in table: print(l)
    print("selected:", sel)


def test():
    env, rows = load("test"); c = cells(rows); sel = json.load(open(os.path.join(HERE, "dev-selection.json")))["selected"]
    out = {"selected_from_dev": sel, "curves": [], "quality_export": [], "controls": {}}
    for m, cfg in CFG["methods"].items():
        for st in cfg["dev_grid_strength"]:
            ent = {"method": m, "strength": st, "cells": {}}
            for t in TS:
                rr = c[(m, float(st), t)]; k = sum(x["exact"] for x in rr); lo, hi = wilson(k, len(rr))
                ent["cells"][t] = {"exact": f"{k}/{len(rr)}", "wilson": [round(lo, 2), round(hi, 2)], "mean_ber": round(float(np.mean([x["ber"] for x in rr])), 4)}
            qq = [r for r in rows if r["kind"] == "quality" and r["method"] == m and float(r["strength"]) == float(st)]
            ent["quality"] = {"embed_psnr_y": round(float(np.mean([r["embed_psnr_y"] for r in qq])), 2), "export_psnr_y": round(float(np.mean([r["psnr_y_export"] for r in qq])), 2),
                              "export_ssim_y": round(float(np.mean([r["ssim_y_export"] for r in qq])), 4), "size_ratio": round(float(np.mean([r["size_ratio"] for r in qq])), 3)}
            out["curves"].append(ent)
    # controls
    for kind in ("control_unmarked", "sham_wrong_key"):
        rr = [r for r in rows if r["kind"] == kind]; k = sum(r["detected"] for r in rr)
        out["controls"][kind] = {"decodes": len(rr), "false_detections": k, "wilson_upper": round(wilson(k, len(rr))[1], 4)}
    # hypotheses
    def get(m, st): return next(e for e in out["curves"] if e["method"] == m and e["strength"] == st)
    h = {}
    if sel.get("ss") is not None:
        e = get("ss", sel["ss"]); ks = []
        for t in CFG["target_set"]:
            k, n = map(int, e["cells"][t]["exact"].split("/")); ks.append(k)
        h["H_O1"] = {"alpha_sel": sel["ss"], "exact_target_set": {t: e["cells"][t]["exact"] for t in CFG["target_set"]}, "supported": all(k >= 15 for k in ks)}
        q = e["quality"]; h["H_O2"] = {"export_psnr_y": q["export_psnr_y"], "size_ratio": q["size_ratio"], "supported": q["export_psnr_y"] >= 43 and q["size_ratio"] <= 1.15}
    else:
        h["H_O1"] = h["H_O2"] = {"supported": False, "note": "SS failed the dev target; no strength selected"}
    a = [r["ber"] for r in rows if r["kind"] == "marked" and r["method"] == "qim" and float(r["strength"]) == 24.0 and r["transform"] == "scale75_crf28"]
    b = [r["ber"] for r in rows if r["kind"] == "marked" and r["method"] == "qim" and float(r["strength"]) == 24.0 and r["transform"] == "fps24_crf28"]
    h["H_O3"] = {"mean_ber_scale75_crf28": round(float(np.mean(a)), 4), "ci": [round(x, 4) for x in boot(a)], "mean_ber_fps24_crf28": round(float(np.mean(b)), 4), "ci_fps": [round(x, 4) for x in boot(b)],
                 "supported": float(np.mean(a)) > float(np.mean(b))}
    out["hypotheses"] = h
    json.dump(out, open(os.path.join(HERE, "summary-test.json"), "w"), indent=1)
    # markdown table
    L = ["| method | strength | embed PSNR_Y | export PSNR_Y | SSIM_Y | size× | " + " | ".join(TS) + " |", "|" + "---|" * (6 + len(TS))]
    for e in out["curves"]:
        q = e["quality"]
        L.append(f"| {e['method']} | {e['strength']} | {q['embed_psnr_y']} | {q['export_psnr_y']} | {q['export_ssim_y']} | {q['size_ratio']} | " + " | ".join(e["cells"][t]["exact"] for t in TS) + " |")
    open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L)); print(json.dumps({"controls": out["controls"], "hypotheses": h}, indent=1))


def quality():
    _, _ = None, None
    rows = [json.loads(l) for l in open(os.path.join(HERE, "results-quality.jsonl"))]
    g = defaultdict(list)
    for r in rows: g[(r["method"], float(r["strength"]))].append(r)
    L = ["| method | strength | PSNR_Y | mean abs d | flat-block mean abs d | frac pix >=3 | p99.9 abs d | flicker std |", "|---|---|---|---|---|---|---|---|"]
    for k in sorted(g):
        v = g[k]; f = lambda n: round(float(np.mean([x[n] for x in v])), 3)
        L.append(f"| {k[0]} | {k[1]:g} | {f('psnr_y')} | {f('mean_abs_d')} | {f('flat_block_mean_abs_d')} | {f('frac_pix_ge3')} | {f('p999_abs_d')} | {f('flicker_std')} |")
    open(os.path.join(HERE, "visibility-proxies.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    {"dev": dev, "test": test, "quality": quality}[sys.argv[1]]()
