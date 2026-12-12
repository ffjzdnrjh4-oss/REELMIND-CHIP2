#!/usr/bin/env python3
"""EXP-047 analysis: python3 analyze.py"""
import json, os, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import numpy as np
from reelmind_chip import lab
CFG = json.load(open(os.path.join(HERE, "config.json"))); FS = CFG["marker"]["fs"]
rows = lab.load_rows(os.path.join(HERE, "results.jsonl"))
dec = [r for r in rows if r.get("kind") == "decode"]; t1 = [r for r in dec if r["tier"] == 1]; t2 = [r for r in dec if r["tier"] == 2]
wk = [r for r in rows if r.get("kind") == "control_wrongkey"]; un = [r for r in rows if r.get("kind") == "control_unmarked"]; ns = [r for r in rows if r.get("kind") == "null_scale"]
pr = lambda k, n: f"{k}/{n} ({100 * k / max(n, 1):.0f}%)"
out, S = [], {}
out.append(f"# EXP-047 results (auto-generated)\n\ntier-1 cells {len(t1)}, tier-2 cells {len(t2)}, wrong-key controls {len(wk)}, unmarked controls {len(un)}, null-scale measurements {len(ns)}\n")
out.append("## Exact content-id recovery by retiming (asetrate Hz; r = Hz/48000; eps = 1/r - 1)\n\n| asetrate | r | eps | fixed | rate scan |\n|---|---|---|---|---|")
for hz in CFG["asetrate_hz"]["tier1"] + CFG["asetrate_hz"]["tier2"]:
    g = [r for r in dec if r["hz"] == hz]
    out.append(f"| {hz} | {hz / FS:.6f} | {FS / hz - 1:+.2e} | {pr(sum(r['fixed_ok'] for r in g), len(g))} | {pr(sum(r['rate_ok'] for r in g), len(g))} |")
out.append("\n| level | codec | fixed at 48000 | rate at 48000 | fixed retimed | rate retimed |\n|---|---|---|---|---|---|")
for L in CFG["levels_db"]:
    for c in CFG["codecs"]:
        a = [r for r in t1 if r["level"] == L and r["codec"] == c and r["hz"] == FS]; b = [r for r in t1 if r["level"] == L and r["codec"] == c and r["hz"] != FS]
        out.append(f"| {L} | {c} | {pr(sum(r['fixed_ok'] for r in a), len(a))} | {pr(sum(r['rate_ok'] for r in a), len(a))} | {pr(sum(r['fixed_ok'] for r in b), len(b))} | {pr(sum(r['rate_ok'] for r in b), len(b))} |")
base = [r for r in t1 if r["hz"] == FS]; shifted = [r for r in t1 if r["hz"] != FS]
rb, fb = sum(r["rate_ok"] for r in base), sum(r["fixed_ok"] for r in base); rs, fs_ = sum(r["rate_ok"] for r in shifted), sum(r["fixed_ok"] for r in shifted)
rel = (rs / max(len(shifted), 1)) / max(rb / max(len(base), 1), 1e-9)
out.append(f"\n## Hypotheses\n\n- **H_V1** retimed tier-1 ({len(shifted)} cells): rate {pr(rs, len(shifted))}, relative to its own 48000 recovery {rb}/{len(base)} = {rel:.2f} (>= 0.90); fixed {pr(fs_, len(shifted))} (<= 25%) -> **{'supported' if rel >= 0.9 and fs_ <= 0.25 * len(shifted) else 'NOT supported'}**")
out.append(f"- **H_V2** no harm at 48000 ({len(base)} cells): rate {rb} vs fixed {fb} (rate >= fixed - 2) -> **{'supported' if rb >= fb - 2 else 'NOT supported'}**")
fd = sum(r["rate_det"] for r in wk + un); fdf = sum(r["fixed_det"] for r in wk + un)
ratios = [r["true_rms"] / r["decoy_rms"] for r in ns if r.get("true_rms") and r.get("decoy_rms")]
rm = float(np.sqrt(np.mean(np.square(ratios)))) if ratios else float("nan")
out.append(f"- **H_V3** controls: rate false detections {fd}/{len(wk) + len(un)} (fixed {fdf}); true-key/decoy z-rms ratio on unmarked (matched search) {rm:.2f} over {len(ratios)} measurements (0.9-1.15) -> **{'supported' if fd == 0 and 0.9 <= rm <= 1.15 else 'NOT supported'}**")
tf = float(np.median([r["fixed_t"] for r in dec])); tr = float(np.median([r["rate_t"] for r in dec]))
out.append(f"- **H_V4** median decode time: fixed {tf:.1f} s, rate {tr:.1f} s (ratio {tr / tf:.2f}; <= 3) -> **{'supported' if tr <= 3 * tf else 'NOT supported'}**")
good = [r for r in shifted if r["rate_ok"]]
errs = np.array([abs(r["rate_eps"] - r["rate_eps_true"]) for r in good]) if good else np.array([])
fr = float(np.mean(errs <= 3e-5)) if len(errs) else float("nan")
out.append(f"- **H_V5** eps accuracy among {len(good)} retimed exact recoveries: |eps_est - eps_true| <= 3e-5 in {100 * fr:.0f}% (>= 90%); median error {np.median(errs) if len(errs) else float('nan'):.1e}, max {errs.max() if len(errs) else float('nan'):.1e} -> **{'supported' if len(errs) and fr >= 0.9 else 'NOT supported'}**")
g2 = [r for r in t2]
out.append(f"- **H_V6** (descriptive) tier-2 (eps +0.6 % / -0.3 %): rate {pr(sum(r['rate_ok'] for r in g2), len(g2))}, fixed {pr(sum(r['fixed_ok'] for r in g2), len(g2))}")
wrong = sum(bool(r.get("rate_wrong_id")) or bool(r.get("fixed_wrong_id")) for r in rows)
out.append(f"- wrong-id valid decodes (either variant): {wrong}")
fails = [(r["host"], r["level"], r["codec"], r["hz"]) for r in shifted if not r["rate_ok"]]
out.append(f"\nrate-scan failures among retimed tier-1 cells ({len(fails)}): {fails[:40]}")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(out) + "\n")
json.dump({"base": [rb, fb, len(base)], "shifted": [rs, fs_, len(shifted)], "rel": rel, "false_det": [fd, fdf], "ratio": rm, "time": [tf, tr], "eps_acc": fr}, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
print("\n".join(out))
