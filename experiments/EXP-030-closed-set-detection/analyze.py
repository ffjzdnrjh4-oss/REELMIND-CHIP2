#!/usr/bin/env python3
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
from reelmind_chip import lab, closed_set as cs
C29 = json.load(open(os.path.join(ROOT, "experiments", "EXP-029-corpus-replication", "config.json")))
CFG = json.load(open(os.path.join(HERE, "config.json")))
R = lab.load_rows(os.path.join(ROOT, "experiments", "EXP-029-corpus-replication", "results.jsonl"))
rng = np.random.default_rng(C29["seed"]); cid = {}
for src, d in C29["sources"].items():
    for st in d["starts"]:
        cid[(src, float(st))] = int(rng.integers(0, 1 << 28))
M = [r for r in R if r["kind"] == "marked"]; W = [r for r in R if r["kind"] == "sham_wrong_key"]
key = lambda r: (r["source"], r["start"], r["cond"], r["transform"])
NULL = {key(r): np.array(r["z"]) for r in W}
sig_global = float(np.sqrt(np.mean(np.concatenate(list(NULL.values())) ** 2)))
sig_file = {k: float(np.sqrt(np.mean(z ** 2))) for k, z in NULL.items()}
out = [f"Null z is NOT unit-variance: rms over all wrong-key rows {sig_global:.2f}; per-file rms 5/50/95th pct = {np.round(np.percentile(list(sig_file.values()), [5, 50, 95]), 2).tolist()} "
       "(static hosts add coherently over frames, so z = S/sqrt(Q) is inflated by content). Primary rule: sigma_z = rms of the SAME file's wrong-key z (a stand-in for decoy-key calibration with 1 decoy key, 108 samples). Conservative variant: one global sigma_z.\n"]
dr = np.random.default_rng(777); DEC = {N: cs.codebook([int(x) for x in dr.choice(1 << 28, size=N - 1, replace=False)]) for N in CFG["candidate_set_sizes"]}
def run(r, N, sigma, true_cid):
    cb = np.vstack([cs.codebook([true_cid]), DEC[N]]); sc = cb @ np.array(r["z"], dtype=np.float32)
    thr = cs.null_threshold(N, CFG["family_wise_alpha"], 108, sigma)
    return int(np.argmax(sc)) == 0 and sc[0] > thr, bool(sc.max() > thr)
res = {}
for N in CFG["candidate_set_sizes"]:
    for r in M:
        res[(id(r), N, "file")] = run(r, N, sig_file[key(r)], cid[(r["source"], float(r["start"]))])[0]
        res[(id(r), N, "glob")] = run(r, N, sig_global, cid[(r["source"], float(r["start"]))])[0]
fail = [r for r in M if not r["exact"]]; ok = [r for r in M if r["exact"]]
out.append(f"blind FEC+CRC decoding: {len(ok)}/{len(M)} exact; failures: {len(fail)}\n\n| N | threshold rule | closed-set recovers (all) | of blind FAILURES | of blind SUCCESSES |\n|---|---|---|---|---|")
for N in CFG["candidate_set_sizes"]:
    for rule in ("file", "glob"):
        a_ = sum(res[(id(r), N, rule)] for r in M); f_ = sum(res[(id(r), N, rule)] for r in fail); s_ = sum(res[(id(r), N, rule)] for r in ok)
        out.append(f"| {N} | {'per-file null' if rule == 'file' else 'global null'} | {a_}/{len(M)} | {f_}/{len(fail)} | {s_}/{len(ok)} |")
out.append("\n### Cells where the two rules differ (N=1000, per-file null): blind vs closed-set, by cond and transform\n\n| cond | transform | blind exact | closed-set | n |\n|---|---|---|---|---|")
for c in sorted({r["cond"] for r in M}):
    for t in C29["transforms"]:
        sel = [r for r in M if r["cond"] == c and r["transform"] == t]
        if any(not r["exact"] for r in sel) or any(not res[(id(r), 1000, "file")] for r in sel):
            out.append(f"| {c} | {t} | {sum(r['exact'] for r in sel)} | {sum(res[(id(r), 1000, 'file')] for r in sel)} | {len(sel)} |")
out.append("\n### False alarms on the 252 sham wrong-key rows (the candidate list contains the clip's true id; any candidate above threshold = false alarm)\n\n| N | rule | accepted | Wilson 95% |\n|---|---|---|---|")
for N in CFG["candidate_set_sizes"]:
    for rule in ("file", "glob"):
        k = 0
        for r in W:
            sg = sig_file[key(r)] if rule == "file" else sig_global
            k += run(r, N, sg, cid[(r["source"], float(r["start"]))])[1]
        lo, hi = lab.wilson(k, len(W)); out.append(f"| {N} | {rule} | {k}/{len(W)} | {lo:.4f}-{hi:.4f} |")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(out) + "\n"); print("\n".join(out))
