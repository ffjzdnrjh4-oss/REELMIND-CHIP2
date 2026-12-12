#!/usr/bin/env python3
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", ".."))
from reelmind_chip import lab
CFG = json.load(open(os.path.join(HERE, "config.json"))); R = lab.load_rows(os.path.join(HERE, "results.jsonl"))
V = [r for r in R if r["kind"] == "visibility"]; D = [r for r in R if r["kind"] == "decode"]; out = []
conds = [c["name"] for c in CFG["conditions"]]; srcs = ["user", "cockatoo", "bbb", "bikes"]
out.append("## Visibility proxies (mean over clips) per condition\n\n| cond | Watson D mean | D p95 | SSIM p5 | PSNR_Y | supra frac | size ratio |\n|---|---|---|---|---|---|---|")
for c in conds:
    v = [r for r in V if r["cond"] == c]; m = lambda k: np.mean([r[k] for r in v])
    out.append(f"| {c} | {m('watson_D_mean'):.2f} | {m('watson_D_p95'):.2f} | {m('ssim_p5'):.3f} | {m('psnr_y'):.1f} | {m('supra_frac'):.3f} | {m('size_ratio'):.2f} |")
out.append("\n## Mean Watson D per source (H_W2: spread across sources)\n\n| cond | " + " | ".join(srcs) + " | max/min |\n|---|" + "---|" * (len(srcs) + 1))
for c in conds:
    ms = [np.mean([r["watson_D_mean"] for r in V if r["cond"] == c and r["source"] == s]) for s in srcs]
    out.append(f"| {c} | " + " | ".join(f"{m:.2f}" for m in ms) + f" | {max(ms) / min(ms):.2f} |")
out.append("\n## Recovery by condition: blind exact (equal weighting) and closed-set hit (N=1000), per transform; n = 12 clips each\n\n| cond | " + " | ".join(CFG["transforms"]) + " | harsh (crf36+abr) closed-set |\n|---|" + "---|" * (len(CFG["transforms"]) + 1))
for c in conds:
    row = []
    for t in CFG["transforms"]:
        d = [r for r in D if r["cond"] == c and r["transform"] == t]
        row.append(f"{sum(r['blind']['none']['exact'] for r in d)} / {sum(r['closed_hit'] for r in d)}")
    hd = [r for r in D if r["cond"] == c and r["transform"] in ("crf36", "abr_x0.5_400k")]
    out.append(f"| {c} | " + " | ".join(row) + f" | {sum(r['closed_hit'] for r in hd)}/{len(hd)} |")
out.append("\n(cell = blind exact / closed-set hit)\n")
# logistic regression: closed-set hit on harsh cells ~ a + b log D + c watson ; cluster bootstrap over clips
def clipkey(r): return (r["source"], r["start"])
vis = {(clipkey(r), r["cond"]): r["watson_D_mean"] for r in V}
rows = [(clipkey(r), np.log(vis[(clipkey(r), r["cond"])]), 1.0 if r["perc"] == "watson" else 0.0, float(r["closed_hit"])) for r in D if r["transform"] in ("crf36", "abr_x0.5_400k")]
def fit(rs):
    X = np.array([[1, r[1], r[2]] for r in rs]); y = np.array([r[3] for r in rs]); b = np.zeros(3)
    for _ in range(60):
        p = 1 / (1 + np.exp(-X @ b)); W = p * (1 - p) + 1e-6
        H_ = X.T @ (X * W[:, None]) + 1e-3 * np.eye(3); g = X.T @ (y - p) - 1e-3 * b
        b = b + np.linalg.solve(H_, g)
    return b
b0 = fit(rows); clips = sorted({r[0] for r in rows}); rng = np.random.default_rng(1); bs = []
for _ in range(2000):
    pick = rng.choice(len(clips), len(clips)); rs = [r for k in pick for r in rows if r[0] == clips[k]]
    try: bs.append(fit(rs))
    except Exception: pass
bs = np.array(bs); lo, hi = np.percentile(bs[:, 2], [2.5, 97.5])
out.append(f"## H_W1 logistic model (closed-set hit on harsh cells; n={len(rows)})\n\nlogit P = {b0[0]:.2f} + {b0[1]:.2f}*log(D) + {b0[2]:.2f}*[watson]; cluster-bootstrap (clips) 95% CI for the Watson coefficient: [{lo:.2f}, {hi:.2f}]\n")
# H_W3 weighting
out.append("## H_W3 detector weighting on Watson-embedded files (blind exact, harsh cells crf36+abr + crf33)\n")
dw = [r for r in D if r["perc"] == "watson" and r["transform"] in ("crf33", "crf36", "abr_x0.5_400k")]
for w in ("none", "mask:1", "mask:-1"):
    out.append(f"- {w}: {sum(r['blind'][w]['exact'] for r in dw)}/{len(dw)}")
for w in ("mask:1", "mask:-1"):
    b = sum(1 for r in dw if r["blind"][w]["exact"] and not r["blind"]["none"]["exact"]); c = sum(1 for r in dw if r["blind"]["none"]["exact"] and not r["blind"][w]["exact"])
    out.append(f"- {w} vs none: only-{w} {b}, only-none {c}, exact McNemar p = {lab.mcnemar_exact(b, c):.3g}")
d4 = [r for r in D if r["transform"] == "scale75_crf28" and r["cond"] in ("std_a3", "w_k0.4")]
out.append("\n## H_W4 sanity on scale75_crf28, mildest conditions\n")
for c in ("std_a3", "w_k0.4"):
    d = [r for r in d4 if r["cond"] == c]; out.append(f"- {c}: blind exact {sum(r['blind']['none']['exact'] for r in d)}/{len(d)}, closed-set {sum(r['closed_hit'] for r in d)}/{len(d)}")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(out) + "\n"); print("\n".join(out))
