#!/usr/bin/env python3
"""EXP-049 analysis: python3 analyze.py (reads results*.jsonl; writes results-table.md, summary.json)."""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import numpy as np
from reelmind_chip import lab
CFG = json.load(open(os.path.join(HERE, "config.json"))); ARMS = [a["name"] for a in CFG["arms"]]; TF = CFG["transforms"]
CORE = ["hflip", "rot180", "rot90", "rot_p2", "rot_m5", "scale0.8_pad", "zoom1.25", "crop916", "screen_record"]; HARD = ["rot3_s0.9_crf30", "mirror_s0.75_crf33"]
rows = []
for f in sorted(glob.glob(os.path.join(HERE, "results*.jsonl"))): rows += lab.load_rows(f)
errs = [r for r in rows if r.get("kind") == "error" or r.get("error") or r.get("estimator") == "error"]
geo = [r for r in rows if r.get("kind") == "geo" and r.get("estimator") in ("n24", "n128")]; q = [r for r in rows if r.get("kind") == "quality"]
pr = lambda k, n: f"{k}/{n} ({100 * k / max(n, 1):.0f}%, CI {100 * lab.wilson(k, n)[0]:.0f}-{100 * lab.wilson(k, n)[1]:.0f}%)"
out = [f"# EXP-049 results (auto-generated)\n\nrows {len(rows)}; paired geo decodes {len(geo)}; harness errors {len(errs)}\n"]
S = {}
idx = {}
for r in geo: idx[(r["source"], r["start"], r["arm"], r["transform"], r["estimator"])] = bool(r["closed_hit"])
keys = sorted({k[:4] for k in idx if (k[:4] + ("n24",)) in idx and (k[:4] + ("n128",)) in idx})
def pair_stats(sel):
    ka = sum(idx[k + ("n24",)] for k in sel); kb = sum(idx[k + ("n128",)] for k in sel)
    b = sum(1 for k in sel if idx[k + ("n128",)] and not idx[k + ("n24",)]); c = sum(1 for k in sel if idx[k + ("n24",)] and not idx[k + ("n128",)])
    return ka, kb, b, c, lab.mcnemar_exact(b, c), len(sel)
out.append("## Paired N=24 vs N=128, closed-set hit, all transforms\n\n| arm | n | N=24 | N=128 | n128-only | n24-only | exact McNemar p |\n|---|---|---|---|---|---|---|")
for a in ARMS:
    ka, kb, b, c, p, n = pair_stats([k for k in keys if k[2] == a]); out.append(f"| {a} | {n} | {ka} | {kb} | {b} | {c} | {p:.3g} |"); S[a] = {"all": [ka, kb, b, c, n]}
ka, kb, b, c, p, n = pair_stats(keys); out.append(f"| **pooled** | {n} | {ka} | {kb} | {b} | {c} | {p:.3g} |"); S["pooled"] = [ka, kb, b, c, n]
out.append("\n## Core set (crop916 only where width >= 1000): closed-set hit per arm and setting\n\n| arm | N=24 | N=128 | mean Watson D | dD vs base | size x | dSize |\n|---|---|---|---|---|---|---|")
base_q = [r for r in q if r["arm"] == "base"]; bD = np.mean([r["vis_watson_D_mean"] for r in base_q]) if base_q else float("nan"); bS = np.mean([r["size_ratio"] for r in base_q]) if base_q else float("nan")
for a in ARMS:
    sel = [k for k in keys if k[2] == a and k[3] in CORE]; ka, kb, b, c, p, n = pair_stats(sel)
    qa = [r for r in q if r["arm"] == a]; D = np.mean([r["vis_watson_D_mean"] for r in qa]) if qa else float("nan"); Sz = np.mean([r["size_ratio"] for r in qa]) if qa else float("nan")
    out.append(f"| {a} | {pr(ka, n)} | {pr(kb, n)} | {D:.2f} | {100 * (D / bD - 1):+.0f}% | {Sz:.2f} | {100 * (Sz / bS - 1):+.0f}% |")
    S[a].update({"core": [ka, kb, n], "D": D, "dD_pct": 100 * (D / bD - 1), "size_pct": 100 * (Sz / bS - 1)})
out.append(f"\nbase arm (no pilots): Watson D {bD:.2f}, size ratio {bS:.2f}")
out.append("\n## Per transform (closed-set hit N=24 -> N=128, all clips)\n\n| transform | " + " | ".join(ARMS) + " |\n|---|" + "---|" * len(ARMS))
for tn in TF:
    cells = []
    for a in ARMS:
        sel = [k for k in keys if k[2] == a and k[3] == tn]
        cells.append(f"{sum(idx[k + ('n24',)] for k in sel)} -> {sum(idx[k + ('n128',)] for k in sel)} /{len(sel)}")
    out.append(f"| {tn} | " + " | ".join(cells) + " |")
out.append("\n## Per source (core set, N=24 -> N=128)\n\n| source | " + " | ".join(ARMS) + " |\n|---|" + "---|" * len(ARMS))
for s in sorted({k[0] for k in keys}):
    out.append(f"| {s} | " + " | ".join(f"{sum(idx[k + ('n24',)] for k in keys if k[0] == s and k[2] == a and k[3] in CORE)} -> {sum(idx[k + ('n128',)] for k in keys if k[0] == s and k[2] == a and k[3] in CORE)} /{sum(1 for k in keys if k[0] == s and k[2] == a and k[3] in CORE)}" for a in ARMS) + " |")
out.append("\n## Hypotheses")
ka, kb, b, c, n = S["pooled"][0], S["pooled"][1], S["pooled"][2], S["pooled"][3], S["pooled"][4]
v1 = kb >= ka - 2 and all(S[a]["all"][1] >= S[a]["all"][0] - 2 for a in ARMS)
out.append(f"- **H_T1** no harm: pooled N=128 {kb} vs N=24 {ka} of {n}; per arm " + ", ".join(f"{a} {S[a]['all'][1]} vs {S[a]['all'][0]}" for a in ARMS) + f" -> **{'supported' if v1 else 'NOT supported'}**")
diag = lambda k: k[0] == "classroom" and k[1] == 4 and k[3] == "screen_record"
bx = sum(1 for k in keys if not diag(k) and idx[k + ("n128",)] and not idx[k + ("n24",)]); cx = sum(1 for k in keys if not diag(k) and idx[k + ("n24",)] and not idx[k + ("n128",)])
out.append(f"- **H_T2** gain beyond the diagnostic file: n128-only {bx}, n24-only {cx} (excluding classroom@4 screen_record; needs difference >= 2); all discordant cells: {b} vs {c}, exact McNemar p = {lab.mcnemar_exact(b, c):.3g} -> **{'supported' if bx - cx >= 2 else 'NOT supported'}**")
dg = [k for k in keys if diag(k)]
out.append(f"- **H_T3** classroom@4 screen_record (fresh key): N=24 {sum(idx[k + ('n24',)] for k in dg)}/{len(dg)}, N=128 {sum(idx[k + ('n128',)] for k in dg)}/{len(dg)} (needs N=128 3/3) -> **{'supported' if len(dg) == 3 and all(idx[k + ('n128',)] for k in dg) else 'NOT supported'}**")
ctl = [r for r in rows if r.get("kind") == "control" and not r.get("error")]
acc = sum(bool(r.get("accepted")) for r in ctl); nacc = sum(int(r.get("null_accepts", 0)) for r in ctl); nt = sum(int(r.get("null_tests", 0)) for r in ctl)
out.append(f"- **H_T4** controls (N=128): {len(ctl)} unmarked decodes, accepted {acc}, extra-decoy null accepts {nacc}/{nt} (Wilson upper {100 * lab.wilson(nacc + acc, max(nt + len(ctl), 1))[1]:.2f}%) -> **{'supported' if acc + nacc == 0 else 'NOT supported'}**")
ta = [r["t_s"] for r in geo if r["estimator"] == "n24"]; tb = [r["t_s"] for r in geo if r["estimator"] == "n128"]
ratio = float(np.median(tb) / np.median(ta)) if ta and tb else float("nan")
out.append(f"- **H_T5** median decode wall time N=24 {np.median(ta):.1f} s, N=128 {np.median(tb):.1f} s, ratio {ratio:.2f} (<= 1.3) -> **{'supported' if ratio <= 1.3 else 'NOT supported'}** (shared-CPU wall time, indicative only)")
c45 = S["K12_a0.45"]["core"]; v6 = "supported" if c45[2] and c45[1] / c45[2] >= 0.9 else ("FALSIFIED" if c45[2] and c45[1] / c45[2] < 0.75 else "not supported (between thresholds)")
out.append(f"- **H_T6** K12_a0.45 core closed-set with N=128 {pr(c45[1], c45[2])} (N=24: {c45[0]}) (>= 90%; falsified < 75%) -> **{v6}**")
low = [a for a in ("K12_a0.45", "K12_a0.6", "K12_a1.0") if S[a]["core"][2] and S[a]["core"][1] / S[a]["core"][2] >= 0.9]
adopt = v1 and acc + nacc == 0 and ratio <= 1.3
out.append(f"\n**Decision by the pre-registered rule:** N_LOCAL_MAXIMA = {128 if adopt else 24}; lowest arm with core >= 90% under N=128: {low[0] if low else 'none'}")
fl = {a: [(k[0], k[1], k[3]) for k in keys if k[2] == a and not idx[k + ("n128",)]] for a in ARMS}
for a in ARMS: out.append(f"\n{a} failures with N=128 ({len(fl[a])}): {fl[a]}")
nb = [(k[0], k[1], k[2], k[3]) for k in keys if idx[k + ("n24",)] and not idx[k + ("n128",)]]
out.append(f"\nCells N=24 recovered and N=128 lost: {nb}")
S["verdicts"] = {"H_T1": bool(v1), "H_T2": bool(bx - cx >= 2), "H_T3": bool(len(dg) == 3 and all(idx[k + ('n128',)] for k in dg)), "H_T4": acc + nacc == 0, "H_T5": bool(ratio <= 1.3), "H_T6": v6, "adopt": bool(adopt), "lowest_core90": low[0] if low else None, "ratio": ratio}
if errs: out.append("\n## Errors\n" + "\n".join(f"- {r.get('source')}@{r.get('start')} {r.get('arm')} {r.get('transform', r.get('stage'))}: {str(r.get('error'))[:120]}" for r in errs[:30]))
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(out) + "\n"); json.dump(S, open(os.path.join(HERE, "summary.json"), "w"), indent=1, default=str)
print("\n".join(out))
