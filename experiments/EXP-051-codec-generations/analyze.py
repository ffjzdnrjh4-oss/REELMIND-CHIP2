#!/usr/bin/env python3
"""EXP-051 analysis: python3 analyze.py (reads results*.jsonl; writes results-table.md, summary.json)."""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import numpy as np
from reelmind_chip import lab
CFG = json.load(open(os.path.join(HERE, "config.json"))); TF = list(CFG["transforms"])
rows = []
for f in sorted(glob.glob(os.path.join(HERE, "results*.jsonl"))): rows += lab.load_rows(f)
errs = [r for r in rows if r.get("kind") == "error" or r.get("error")]
geo = [r for r in rows if r.get("kind") == "geo" and "error" not in r]
pr = lambda k, n: f"{k}/{n} ({100 * k / max(n, 1):.0f}%, CI {100 * lab.wilson(k, n)[0]:.0f}-{100 * lab.wilson(k, n)[1]:.0f}%)"
out = [f"# EXP-051 results (auto-generated)\n\nrows {len(rows)}; decodes {len(geo)}; harness errors {len(errs)}\n", "## Closed-set and blind recovery per transform (16 clips)\n\n| transform | closed-set | blind exact | median kbps | kbps vs x264_crf28 |\n|---|---|---|---|---|"]
ref = {(r["source"], r["start"]): r["kbps"] for r in geo if r["transform"] == "x264_crf28"}
S = {}
for tn in TF:
    g = [r for r in geo if r["transform"] == tn]; k = sum(r["closed_hit"] for r in g); e = sum(r["exact"] for r in g)
    rel = float(np.median([r["kbps"] / ref[(r["source"], r["start"])] for r in g if (r["source"], r["start"]) in ref])) if g else float("nan")
    out.append(f"| {tn} | {pr(k, len(g))} | {e}/{len(g)} | {np.median([r['kbps'] for r in g]):.0f} | x{rel:.2f} |"); S[tn] = [k, len(g), e]
out.append("\n## Per source (closed-set hits over the transforms of H_X1-H_X3)\n")
fl = {tn: [(r["source"], r["start"]) for r in geo if r["transform"] == tn and not r["closed_hit"]] for tn in TF}
for tn in TF:
    if fl[tn]: out.append(f"- {tn}: missed {fl[tn]}")
c = lambda tn: S[tn][0]
ctl = [r for r in rows if r.get("kind") == "control" and not r.get("error")]
acc = sum(bool(r.get("accepted")) for r in ctl); nacc = sum(int(r.get("null_accepts", 0)) for r in ctl); nt = sum(int(r.get("null_tests", 0)) for r in ctl)
out.append("\n## Hypotheses")
v = {}
v["H_X1"] = c("x265_crf28") >= 14; out.append(f"- **H_X1** x265_crf28 {c('x265_crf28')}/16 (>= 14) -> **{'supported' if v['H_X1'] else 'NOT supported'}**")
v["H_X2"] = c("svtav1_crf35") >= 12 and c("aom_crf35") >= 12; out.append(f"- **H_X2** svtav1_crf35 {c('svtav1_crf35')}/16, aom_crf35 {c('aom_crf35')}/16 (each >= 12) -> **{'supported' if v['H_X2'] else 'NOT supported'}**")
v["H_X3"] = c("x264_crf28_x2") >= 14 and c("chain_av1_x264") >= 10 and c("chain_scale_x2") >= 10
out.append(f"- **H_X3** x264_crf28_x2 {c('x264_crf28_x2')}/16 (>= 14), chain_av1_x264 {c('chain_av1_x264')}/16 (>= 10), chain_scale_x2 {c('chain_scale_x2')}/16 (>= 10) -> **{'supported' if v['H_X3'] else 'NOT supported'}**")
v["H_X4"] = acc + nacc == 0; out.append(f"- **H_X4** controls: {len(ctl)} unmarked decodes, accepted {acc}, extra-decoy null accepts {nacc}/{nt} -> **{'supported' if v['H_X4'] else 'NOT supported'}**")
out.append("- **H_X5** descriptive: " + "; ".join(f"{tn} {c(tn)}/16" for tn in ("x265_crf34", "svtav1_crf45", "aom_crf45", "x264_crf28_x4")))
S["verdicts"] = v
if errs: out.append("\n## Errors\n" + "\n".join(f"- {r.get('source')}@{r.get('start')} {r.get('transform', r.get('stage'))}: {str(r.get('error'))[:120]}" for r in errs[:30]))
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(out) + "\n"); json.dump(S, open(os.path.join(HERE, "summary.json"), "w"), indent=1, default=str)
print("\n".join(out))
