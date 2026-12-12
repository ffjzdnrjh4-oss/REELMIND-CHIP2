#!/usr/bin/env python3
import json, os, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", ".."))
from reelmind_chip import lab
CFG = json.load(open(os.path.join(HERE, "config.json"))); R = lab.load_rows(os.path.join(HERE, "results.jsonl"))
M = [r for r in R if r["kind"] == "marked"]; out = []
def fmt(k, n, lo, hi): return f"{k}/{n} ({lo:.2f}-{hi:.2f})"
out.append("## Exact recovery (CRC ok and 48/48 bits) per source x condition, Wilson 95% CI\n")
srcs = list(CFG["sources"]); conds = [c["name"] for c in CFG["conditions"]]
for setname, tl in (("mild", CFG["mild"]), ("harsh", CFG["harsh"]), ("all", CFG["transforms"])):
    out.append(f"\n### {setname} transforms {tl}\n\n| source | " + " | ".join(conds) + " |\n|---|" + "---|" * len(conds))
    for s in srcs + ["POOLED"]:
        out.append(f"| {s} | " + " | ".join(fmt(*lab.rate(M, lambda r: r["transform"] in tl and r["cond"] == c and (s == "POOLED" or r["source"] == s))) for c in conds) + " |")
out.append("\n## Per transform, pooled over sources\n\n| transform | " + " | ".join(conds) + " |\n|---|" + "---|" * len(conds))
for t in CFG["transforms"]:
    out.append(f"| {t} | " + " | ".join(fmt(*lab.rate(M, lambda r: r["transform"] == t and r["cond"] == c)) for c in conds) + " |")
out.append("\n## Paired comparisons over (clip x transform) cells (exact McNemar)\n")
idx = {(r["source"], r["start"], r["transform"], r["cond"]): r["exact"] for r in M}
for A, B in (("a12_n2", "a8_n10"), ("a6_n10", "a8_n10")):
    b = sum(1 for k, v in idx.items() if k[3] == A and v and not idx[k[:3] + (B,)]); c = sum(1 for k, v in idx.items() if k[3] == B and v and not idx[k[:3] + (A,)])
    out.append(f"- {A} vs {B}: {A}-only {b}, {B}-only {c}, p = {lab.mcnemar_exact(b, c):.3g}")
out.append("\n## Quality of the exported marked master vs unmarked master (mean per source x condition)\n\n| source | cond | PSNR_Y | SSIM_Y | size ratio |\n|---|---|---|---|---|")
Q = [r for r in R if r["kind"] == "quality"]
for s in srcs:
    for c in conds:
        q = [r for r in Q if r["source"] == s and r["cond"] == c]
        out.append(f"| {s} | {c} | {sum(r['psnr_y'] for r in q)/len(q):.1f} | {sum(r['ssim_y'] for r in q)/len(q):.4f} | {sum(r['size_ratio'] for r in q)/len(q):.2f} |")
out.append("\n## Controls\n")
for kind in ("sham_wrong_key", "control_unmarked"):
    sel = [r for r in R if r["kind"] == kind]; k = sum(1 for r in sel if r["detected"]); lo, hi = lab.wilson(k, len(sel))
    out.append(f"- {kind}: {k}/{len(sel)} detections (Wilson upper bound {hi:.4f})")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(out) + "\n"); print("\n".join(out))
