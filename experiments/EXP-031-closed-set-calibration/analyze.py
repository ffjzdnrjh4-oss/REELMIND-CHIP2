#!/usr/bin/env python3
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", ".."))
from reelmind_chip import lab
R = lab.load_rows(os.path.join(HERE, "results.jsonl")); M = [r for r in R if r["kind"] == "marked"]; U = [r for r in R if r["kind"] == "unmarked"]; out = []
out.append(f"marked true-key decodes: {len(M)}; unmarked: {len(U)}\n")
ok = [r for r in M if r["blind_exact"]]; bad = [r for r in M if not r["blind_exact"]]
out.append(f"- blind FEC+CRC exact: {len(ok)}/{len(M)}; closed-set (N=1000, calibrated) hit: {sum(r['closed_hit'] for r in M)}/{len(M)}")
out.append(f"- among blind successes: closed-set hit {sum(r['closed_hit'] for r in ok)}/{len(ok)}; among blind failures: {sum(r['closed_hit'] for r in bad)}/{len(bad)}")
out.append("\n| cond | transform | blind exact | closed hit | n |\n|---|---|---|---|---|")
for c in sorted({r['cond'] for r in M}):
    for t in sorted({r['transform'] for r in M}):
        s = [r for r in M if r['cond'] == c and r['transform'] == t]; out.append(f"| {c} | {t} | {sum(bool(r['blind_exact']) for r in s)} | {sum(r['closed_hit'] for r in s)} | {len(s)} |")
nt = sum(r["null_tests"] for r in R); na = sum(r["null_accepts"] for r in R); ua = sum(r["accepted_any"] for r in U)
out.append(f"\n## False alarms\n- wrong-key null decodes (test decoys on marked and unmarked files): {na}/{nt} accepted; unmarked files with TRUE key: {ua}/{len(U)} accepted")
tot_n = nt + len(U); tot_k = na + ua; lo, hi = lab.wilson(tot_k, tot_n); out.append(f"- pooled null: {tot_k}/{tot_n} (Wilson 95% {lo:.4f}-{hi:.4f}); nominal family-wise alpha 0.001 -> expected {0.001 * tot_n:.1f}")
sm = {}
for r in R:
    sm.setdefault((r["source"], r["start"], r["transform"], r["kind"]), []).append(r["sigma_null"])
ratios = [np.median(sm[(k[0], k[1], k[2], "marked")]) / np.median(sm[(k[0], k[1], k[2], "unmarked")]) for k in sm if k[3] == "marked" and (k[0], k[1], k[2], "unmarked") in sm]
out.append(f"- sigma_null marked/unmarked median ratio per clip-transform: 5/50/95th pct {np.round(np.percentile(ratios, [5, 50, 95]), 2).tolist()}")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(out) + "\n"); print("\n".join(out))
