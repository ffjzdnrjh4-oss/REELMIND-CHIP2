#!/usr/bin/env python3
"""EXP-029b: pools the unaffected rows of EXP-029 (cockatoo@5 and @10 excluded; experiments/ERRATA-cockatoo-seek.md) with the clean re-run of those two excerpts
(results_clean_cockatoo.jsonl). python3 analyze_clean.py -> results-table-clean.md"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", ".."))
from reelmind_chip import lab
CFG = json.load(open(os.path.join(HERE, "config.json"))); conds = [c["name"] for c in CFG["conditions"]]
os.environ["REELMIND_EXCLUDE"] = "cockatoo:5,cockatoo:10"; orig = lab.load_rows(os.path.join(HERE, "results.jsonl")); del os.environ["REELMIND_EXCLUDE"]
clean = lab.load_rows(os.path.join(HERE, "results_clean_cockatoo.jsonl"))
allr = orig + clean; M = [r for r in allr if r["kind"] == "marked"]; MC = [r for r in clean if r["kind"] == "marked"]; MO = [r for r in orig if r["kind"] == "marked"]
fm = lambda k, n, lo, hi: f"{k}/{n} ({lo:.2f}-{hi:.2f})"
out = ["# EXP-029b — clean re-run of cockatoo@5 and @10 pooled with the unaffected EXP-029 rows (auto-generated)\n"]
S = {}
for setname, tl in (("mild", CFG["mild"]), ("harsh", CFG["harsh"]), ("all", CFG["transforms"])):
    out.append(f"\n### {setname} transforms {tl}: exact recovery (CRC ok, 48/48 bits)\n\n| set | " + " | ".join(conds) + " |\n|---|" + "---|" * len(conds))
    for name, rows in (("original rows without cockatoo@5/@10", MO), ("clean cockatoo@5/@10", MC), ("POOLED", M)):
        out.append(f"| {name} | " + " | ".join(fm(*lab.rate(rows, lambda r, c=c: r["transform"] in tl and r["cond"] == c)) for c in conds) + " |")
    S[setname] = {c: lab.rate(M, lambda r, c=c: r["transform"] in tl and r["cond"] == c)[:2] for c in conds}
out.append("\n## Paired comparisons over (clip x transform) cells, pooled (exact McNemar)\n")
idx = {(r["source"], r["start"], r["transform"], r["cond"]): r["exact"] for r in M}
for A, B in (("a12_n2", "a8_n10"), ("a6_n10", "a8_n10")):
    b = sum(1 for k, v in idx.items() if k[3] == A and v and not idx.get(k[:3] + (B,), False)); c = sum(1 for k, v in idx.items() if k[3] == B and v and not idx.get(k[:3] + (A,), False))
    out.append(f"- {A} vs {B}: {A}-only {b}, {B}-only {c}, p = {lab.mcnemar_exact(b, c):.3g}")
Q = [r for r in clean if r["kind"] == "quality"]
out.append("\n## Quality of the clean cockatoo excerpts (marked master vs unmarked master)\n\n| clip | cond | PSNR_Y | SSIM_Y | size ratio |\n|---|---|---|---|---|")
for r in Q:
    out.append(f"| cockatoo@{r['start']} | {r['cond']} | {r['psnr_y']:.1f} | {r['ssim_y']:.4f} | {r['size_ratio']:.2f} |")
out.append("\n## Controls in the clean rows\n")
for kind in ("sham_wrong_key", "control_unmarked"):
    sel = [r for r in clean if r["kind"] == kind]; k = sum(1 for r in sel if r["detected"]); lo, hi = lab.wilson(k, len(sel)); out.append(f"- {kind}: {k}/{len(sel)} detections (Wilson upper bound {hi:.4f})")
open(os.path.join(HERE, "results-table-clean.md"), "w").write("\n".join(out) + "\n"); json.dump(S, open(os.path.join(HERE, "summary-clean.json"), "w"), indent=1)
print("\n".join(out))
