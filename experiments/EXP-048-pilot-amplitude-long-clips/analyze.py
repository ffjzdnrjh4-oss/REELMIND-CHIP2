#!/usr/bin/env python3
"""EXP-048 analysis: python3 analyze.py"""
import json, os, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import numpy as np
from reelmind_chip import lab
CFG = json.load(open(os.path.join(HERE, "config.json")))
import glob
_files = sorted(glob.glob(os.path.join(HERE, "results*.jsonl")))
_by = {f: lab.load_rows(f) for f in _files}
# the run was split over two processes (A: pbc, store, fruit; B: faces, bolt). A was stopped after it had started to duplicate B's first job, so
# rows of sources that results_b.jsonl owns are taken from results_b.jsonl only (this drops one duplicate 'faces base' quality row from results.jsonl).
_b_src = {r.get("source") for r in _by.get(os.path.join(HERE, "results_b.jsonl"), []) if r.get("source")}
rows = [r for f in _files for r in _by[f] if not (f.endswith("results.jsonl") and r.get("source") in _b_src)]
geo = [r for r in rows if r.get("kind") == "geo" and r.get("sync_frames")]; ctl = [r for r in rows if r.get("kind") == "control"]; qual = [r for r in rows if r.get("kind") == "quality"]
errs = [r for r in rows if r.get("kind") == "error" or (r.get("kind") in ("geo", "control") and r.get("error"))]
arms = [a["name"] for a in CFG["arms"]]; SF = CFG["sync_frames"]; core = CFG["transforms_core"]; hard = CFG["transforms_hard"]
pr = lambda k, n: f"{k}/{n} ({100 * k / max(n, 1):.0f}%, CI {lab.wilson(k, n)[0] * 100:.0f}-{lab.wilson(k, n)[1] * 100:.0f}%)"
def cnt(arm, sf, tl):
    g = [r for r in geo if r["arm"] == arm and r["sync_frames"] == sf and r["transform"] in tl]; return sum(r["closed_hit"] for r in g), len(g)
out = [f"# EXP-048 results (auto-generated)\n\nrows {len(rows)}, geometric decodes {len(geo)}, controls {len(ctl)}, errors {len(errs)}\n"]
out.append("## Closed-set hit by arm and sync frames (core = 8 transforms x 5 clips = 40; hard = 2 x 5 = 10)\n\n| arm | sync | core | hard |\n|---|---|---|---|")
S = {}
for a in arms:
    for sf in SF:
        c, n = cnt(a, sf, core); h, m = cnt(a, sf, hard); S[(a, sf)] = (c, n, h, m); out.append(f"| {a} | {sf} | {pr(c, n)} | {pr(h, m)} |")
out.append("\n## Per transform (closed-set hit, 5 clips)\n\n| transform | " + " | ".join(f"{a} s{sf}" for a in arms for sf in SF) + " |\n|---|" + "---|" * (len(arms) * len(SF)))
for tn in core + hard:
    out.append(f"| {tn} | " + " | ".join("{}/{}".format(*cnt(a, sf, [tn])) for a in arms for sf in SF) + " |")
out.append("\n## Cost (relative to the base arm on the same clips; unvalidated proxies)\n\n| arm | mean Watson D | dD | size ratio | dSize | SSIM_Y p5 | PSNR_Y |\n|---|---|---|---|---|---|---|")
qb = [r for r in qual if r["arm"] == "base"]; Db = float(np.mean([r["vis_watson_D_mean"] for r in qb])) if qb else float("nan"); Sb = float(np.mean([r["size_ratio"] for r in qb])) if qb else float("nan")
cost = {}
for a in ["base"] + arms:
    q = [r for r in qual if r["arm"] == a]
    if not q: continue
    D = float(np.mean([r["vis_watson_D_mean"] for r in q])); sz = float(np.mean([r["size_ratio"] for r in q])); cost[a] = (D, sz)
    out.append(f"| {a} | {D:.2f} | {100 * (D / Db - 1):+.0f}% | {sz:.2f} | {100 * (sz / Sb - 1):+.0f}% | {np.mean([r['vis_ssim_p5'] for r in q]):.3f} | {np.mean([r['psnr_y'] for r in q]):.1f} |")
c6, n6 = S.get(("K12_a0.6", 200), (0, 0, 0, 0))[:2]
h1 = n6 > 0 and c6 >= 36
gain = sum(S[(a, 200)][0] + S[(a, 200)][2] - S[(a, 60)][0] - S[(a, 60)][2] for a in arms if (a, 200) in S)
h2 = gain >= 6
low = [a for a in ("K12_a0.45", "K12_a0.3") if (a, 200) in S and S[(a, 200)][0] >= 36]
h3 = bool(low)
fa = sum(r["accepted"] for r in ctl if "accepted" in r); fn = sum(r.get("null_accepts", 0) for r in ctl); ftests = sum(r.get("null_tests", 0) for r in ctl)
out.append("\n## Hypotheses\n")
out.append(f"- **H_L1** K12_a0.6, sync 200: core {c6}/{n6} (>= 36/40) -> **{'supported' if h1 else 'NOT supported'}**")
out.append(f"- **H_L2** more sync frames: summed over the three arms (core + hard, 50 cells each) sync 200 minus sync 60 = {gain:+d} (>= +6) -> **{'supported' if h2 else 'NOT supported'}**")
out.append(f"- **H_L3** lower amplitude suffices (sync 200, core >= 36/40): {low if low else 'none'} -> **{'supported' if h3 else 'NOT supported'}**")
out.append(f"- **H_L5** controls: {len(ctl)} unmarked decodes, accepted {fa}; extra-decoy null accepts {fn}/{ftests} -> **{'supported' if fa == 0 and fn == 0 else 'NOT supported'}**")
tt = float(np.median([r["t_s"] for r in geo])) if geo else float("nan")
out.append(f"- median decode time {tt:.0f} s; sync-not-found rate: " + ", ".join(f"{a} s{sf} {sum(1 for r in geo if r['arm'] == a and r['sync_frames'] == sf and not r['sync'])}/{sum(1 for r in geo if r['arm'] == a and r['sync_frames'] == sf)}" for a in arms for sf in SF))
rec = (low[-1] if low else "K12_a0.6") if h3 else "K12_a0.6"
out.append(f"\n**Recommendation by the pre-registered rule:** pilot arm for clips >= 8 s: {low[-1] if low else 'K12_a0.6 (unchanged)'}; default --sync-frames: {200 if h2 else 60}")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(out) + "\n")
json.dump({"core": {f"{a}_s{sf}": S[(a, sf)] for (a, sf) in S}, "cost": cost, "h": {"H_L1": h1, "H_L2": h2, "H_L3": h3}, "gain": gain, "low": low}, open(os.path.join(HERE, "summary.json"), "w"), indent=1, default=float)
print("\n".join(out))
