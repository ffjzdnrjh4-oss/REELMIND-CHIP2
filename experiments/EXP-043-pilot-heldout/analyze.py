#!/usr/bin/env python3
"""EXP-043 analysis: python3 analyze.py (reads results*.jsonl; writes results-table.md, summary.json)."""
import glob, json, os, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import numpy as np
from reelmind_chip import lab
CFG = json.load(open(os.path.join(HERE, "config.json"))); ARMS = [a["name"] for a in CFG["arms"]]; CORE = CFG["core_set"]; HARD = ["rot3_s0.9_crf30", "mirror_s0.75_crf33"]
rows = []
for f in sorted(glob.glob(os.path.join(HERE, "results*.jsonl"))): rows += lab.load_rows(f)
errs = [r for r in rows if r.get("kind") == "error" or r.get("error")]
out, S = [], {}
pr = lambda k, n: f"{k}/{n} ({100 * k / max(n, 1):.0f}%, CI {100 * lab.wilson(k, n)[0]:.0f}-{100 * lab.wilson(k, n)[1]:.0f}%)"
geo = [r for r in rows if r.get("kind") == "geo"]; q = [r for r in rows if r.get("kind") == "quality"]
out.append(f"# EXP-043 results (auto-generated)\n\nrows {len(rows)}; geo decodes {len(geo)}; harness errors/rows with error field {len(errs)}\n")
out.append("## Core set (9 transforms; crop916 only where width >= 1000): closed-set hit per arm\n\n| arm | pooled | landscape | vertical | mean Watson D | dD vs base | size x | dSize | PSNR_Y |\n|---|---|---|---|---|---|---|---|---|")
base_q = [r for r in q if r["arm"] == "base"]; bD = np.mean([r["vis_watson_D_mean"] for r in base_q]) if base_q else float("nan"); bS = np.mean([r["size_ratio"] for r in base_q]) if base_q else float("nan")
VERT = {"classroom916", "fruit916"}
for a in ARMS:
    c = [r for r in geo if r["arm"] == a and r["transform"] in CORE]; k = sum(bool(r["closed_hit"]) for r in c)
    kl = sum(bool(r["closed_hit"]) for r in c if r["source"] not in VERT); nl = sum(1 for r in c if r["source"] not in VERT)
    kv = sum(bool(r["closed_hit"]) for r in c if r["source"] in VERT); nv = sum(1 for r in c if r["source"] in VERT)
    qa = [r for r in q if r["arm"] == a]; D = np.mean([r["vis_watson_D_mean"] for r in qa]) if qa else float("nan"); Sz = np.mean([r["size_ratio"] for r in qa]) if qa else float("nan")
    out.append(f"| {a} | {pr(k, len(c))} | {pr(kl, nl)} | {pr(kv, nv)} | {D:.2f} | {100 * (D / bD - 1):+.0f}% | {Sz:.2f} | {100 * (Sz / bS - 1):+.0f}% | {np.mean([r['psnr_y'] for r in qa]):.1f} |")
    S[a] = {"core": [k, len(c)], "landscape": [kl, nl], "vertical": [kv, nv], "D": D, "dD_pct": 100 * (D / bD - 1), "size_pct": 100 * (Sz / bS - 1)}
out.append(f"\nbase arm: Watson D {bD:.2f}, size ratio {bS:.2f}, PSNR_Y {np.mean([r['psnr_y'] for r in base_q]) if base_q else float('nan'):.1f}")
out.append("\n## Per transform (closed-set hit, all clips)\n\n| transform | " + " | ".join(ARMS) + " |\n|---|" + "---|" * len(ARMS))
for tn in CFG["transforms"]:
    cells = []
    for a in ARMS:
        c = [r for r in geo if r["arm"] == a and r["transform"] == tn]; cells.append(f"{sum(bool(r['closed_hit']) for r in c)}/{len(c)}")
    out.append(f"| {tn} | " + " | ".join(cells) + " |")
out.append("\n## Per source (core set, closed-set hit)\n\n| source | " + " | ".join(ARMS) + " |\n|---|" + "---|" * len(ARMS))
for s in sorted({r["source"] for r in geo}):
    out.append(f"| {s} | " + " | ".join(f"{sum(bool(r['closed_hit']) for r in geo if r['arm'] == a and r['source'] == s and r['transform'] in CORE)}/{sum(1 for r in geo if r['arm'] == a and r['source'] == s and r['transform'] in CORE)}" for a in ARMS) + " |")
# hypotheses
c = S.get("K12_a0.6", {"core": [0, 0]}); k, n = c["core"]
v1 = "supported" if n and k / n >= 0.9 else ("FALSIFIED" if n and k / n < 0.75 else "not supported (between thresholds)")
out.append(f"\n## Pre-registered hypotheses\n\n- **H_Q1** K12_a0.6 core closed-set {pr(k, n)} (>= 90%; falsified < 75%) -> **{v1}**")
v2 = c.get("dD_pct", 1e9) <= 40 and c.get("size_pct", 1e9) <= 15
out.append(f"- **H_Q2** K12_a0.6 cost: Watson D {c.get('dD_pct', float('nan')):+.0f}% (<= +40%), size {c.get('size_pct', float('nan')):+.0f}% (<= +15%) -> **{'supported' if v2 else 'NOT supported'}**")
cheaper = [a for a in ARMS[1:] if S[a]["core"][1] and S[a]["core"][0] / S[a]["core"][1] >= 0.9 and S[a]["D"] < S["K12_a0.6"]["D"]]
best = min(cheaper, key=lambda a: S[a]["D"]) if cheaper else None
out.append(f"- **H_Q3** cheaper arm with core >= 90% and lower D than K12_a0.6: {cheaper or 'none'} -> **{'supported' if cheaper else 'NOT supported'}**" + (f" (lowest D: {best})" if best else ""))
out.append("- **H_Q4** hard combined cases (closed-set hit): " + "; ".join(f"{a}: " + ", ".join(f"{t} {sum(bool(r['closed_hit']) for r in geo if r['arm'] == a and r['transform'] == t)}/{sum(1 for r in geo if r['arm'] == a and r['transform'] == t)}" for t in HARD) for a in ARMS))
ctl = [r for r in rows if r.get("kind") == "control" and not r.get("error")]
acc = sum(bool(r.get("accepted")) for r in ctl); nacc = sum(int(r.get("null_accepts", 0)) for r in ctl); nt = sum(int(r.get("null_tests", 0)) for r in ctl)
out.append(f"- **H_Q5** controls: {len(ctl)} unmarked decodes, accepted {acc}, extra-decoy null accepts {nacc}/{nt} (Wilson upper {100 * lab.wilson(nacc + acc, max(nt + len(ctl), 1))[1]:.2f}%) -> **{'supported' if acc + nacc == 0 else 'NOT supported'}**")
fl = [(r["source"], r["start"], r["transform"], r.get("sync")) for r in geo if r["arm"] == "K12_a0.6" and not r["closed_hit"]]
out.append(f"- **H_Q6** K12_a0.6 failures (source, start, transform, sync found): {fl}")
S["verdicts"] = {"H_Q1": v1, "H_Q2": bool(v2), "H_Q3": cheaper, "H_Q5": acc + nacc == 0, "failures_K12_a0.6": fl}
if errs: out.append("\n## Errors\n" + "\n".join(f"- {r.get('source')}@{r.get('start')} {r.get('arm')} {r.get('transform', r.get('stage'))}: {str(r.get('error'))[:120]}" for r in errs[:30]))
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(out) + "\n"); json.dump(S, open(os.path.join(HERE, "summary.json"), "w"), indent=1, default=str)
print("\n".join(out))
