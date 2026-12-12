#!/usr/bin/env python3
"""EXP-046 analysis: python3 analyze.py (reads results*.jsonl; writes results-table.md, summary.json)."""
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
geo = [r for r in rows if r.get("kind") == "geo" and r.get("estimator") in ("old", "new")]; q = [r for r in rows if r.get("kind") == "quality"]
pr = lambda k, n: f"{k}/{n} ({100 * k / max(n, 1):.0f}%, CI {100 * lab.wilson(k, n)[0]:.0f}-{100 * lab.wilson(k, n)[1]:.0f}%)"
out = [f"# EXP-046 results (auto-generated)\n\nrows {len(rows)}; paired geo decodes {len(geo)}; harness errors {len(errs)}\n"]
S = {}
# pairing
idx = {}
for r in geo: idx[(r["source"], r["start"], r["arm"], r["transform"], r["estimator"])] = bool(r["closed_hit"])
keys = sorted({k[:4] for k in idx if (k[:4] + ("old",)) in idx and (k[:4] + ("new",)) in idx})
def pair_stats(sel):
    ko = sum(idx[k + ("old",)] for k in sel); kn = sum(idx[k + ("new",)] for k in sel)
    b = sum(1 for k in sel if idx[k + ("new",)] and not idx[k + ("old",)]); c = sum(1 for k in sel if idx[k + ("old",)] and not idx[k + ("new",)])
    return ko, kn, b, c, lab.mcnemar_exact(b, c), len(sel)
out.append("## Paired old (N=3) vs new (N=24) estimator, closed-set hit, all 11 transforms\n\n| arm | n | old | new | new-only | old-only | McNemar p |\n|---|---|---|---|---|---|---|")
for a in ARMS:
    ko, kn, b, c, p, n = pair_stats([k for k in keys if k[2] == a]); out.append(f"| {a} | {n} | {ko} | {kn} | {b} | {c} | {p:.3g} |"); S[a] = {"all": [ko, kn, b, c, n]}
ko, kn, b, c, p, n = pair_stats(keys); out.append(f"| **pooled** | {n} | {ko} | {kn} | {b} | {c} | {p:.3g} |"); S["pooled"] = [ko, kn, b, c, n]
out.append("\n## Core set (9 transforms; crop916 only where width >= 1000): closed-set hit per arm and estimator\n\n| arm | old | new | mean Watson D | dD vs base | size x | dSize |\n|---|---|---|---|---|---|---|")
base_q = [r for r in q if r["arm"] == "base"]; bD = np.mean([r["vis_watson_D_mean"] for r in base_q]) if base_q else float("nan"); bS = np.mean([r["size_ratio"] for r in base_q]) if base_q else float("nan")
for a in ARMS:
    sel = [k for k in keys if k[2] == a and k[3] in CORE]; ko, kn, b, c, p, n = pair_stats(sel)
    qa = [r for r in q if r["arm"] == a]; D = np.mean([r["vis_watson_D_mean"] for r in qa]) if qa else float("nan"); Sz = np.mean([r["size_ratio"] for r in qa]) if qa else float("nan")
    out.append(f"| {a} | {pr(ko, n)} | {pr(kn, n)} | {D:.2f} | {100 * (D / bD - 1):+.0f}% | {Sz:.2f} | {100 * (Sz / bS - 1):+.0f}% |")
    S[a].update({"core": [ko, kn, n], "D": D, "dD_pct": 100 * (D / bD - 1), "size_pct": 100 * (Sz / bS - 1)})
out.append(f"\nbase arm (no pilots): Watson D {bD:.2f}, size ratio {bS:.2f}")
out.append("\n## Per transform (closed-set hit old -> new, all clips)\n\n| transform | " + " | ".join(ARMS) + " |\n|---|" + "---|" * len(ARMS))
for tn in TF:
    cells = []
    for a in ARMS:
        sel = [k for k in keys if k[2] == a and k[3] == tn]
        cells.append(f"{sum(idx[k + ('old',)] for k in sel)} -> {sum(idx[k + ('new',)] for k in sel)} /{len(sel)}")
    out.append(f"| {tn} | " + " | ".join(cells) + " |")
out.append("\n## Per source (core set, closed-set hit old -> new)\n\n| source | " + " | ".join(ARMS) + " |\n|---|" + "---|" * len(ARMS))
for s in sorted({k[0] for k in keys}):
    out.append(f"| {s} | " + " | ".join(f"{sum(idx[k + ('old',)] for k in keys if k[0] == s and k[2] == a and k[3] in CORE)} -> {sum(idx[k + ('new',)] for k in keys if k[0] == s and k[2] == a and k[3] in CORE)} /{sum(1 for k in keys if k[0] == s and k[2] == a and k[3] in CORE)}" for a in ARMS) + " |")
out.append("\n## Hypotheses")
ko, kn, b, c, p, n = S["pooled"][0], S["pooled"][1], S["pooled"][2], S["pooled"][3], lab.mcnemar_exact(S["pooled"][2], S["pooled"][3]), S["pooled"][4]
v1 = kn >= ko - 2 and all(S[a]["all"][1] >= S[a]["all"][0] - 2 for a in ARMS)
out.append(f"- **H_R1** no harm: pooled new {kn} vs old {ko} of {n} (new >= old - 2); per arm " + ", ".join(f"{a} {S[a]['all'][1]} vs {S[a]['all'][0]}" for a in ARMS) + f" -> **{'supported' if v1 else 'NOT supported'}**")
out.append(f"- **H_R2** gain: new-only {b}, old-only {c} (needs new-only >= old-only + 4), exact McNemar p = {p:.3g} -> **{'supported' if b >= c + 4 else 'NOT supported'}**")
cn = S["K12_a0.6"]["core"]; v3 = "supported" if cn[2] and cn[1] / cn[2] >= 0.9 else ("FALSIFIED" if cn[2] and cn[1] / cn[2] < 0.75 else "not supported (between thresholds)")
out.append(f"- **H_R3** K12_a0.6 core closed-set with the new estimator {pr(cn[1], cn[2])} (old {cn[0]}) (>= 90%; falsified < 75%) -> **{v3}**")
cl = [k for k in keys if k[0] == "classroom" and k[2] == "K12_a1.5" and k[3] == "screen_record"]
out.append(f"- **H_R4** classroom screen_record, K12_a1.5: old {sum(idx[k + ('old',)] for k in cl)}/{len(cl)}, new {sum(idx[k + ('new',)] for k in cl)}/{len(cl)} (needs new 2/2) -> **{'supported' if cl and all(idx[k + ('new',)] for k in cl) else 'NOT supported'}**")
ctl = [r for r in rows if r.get("kind") == "control" and not r.get("error")]
acc = sum(bool(r.get("accepted")) for r in ctl); nacc = sum(int(r.get("null_accepts", 0)) for r in ctl); nt = sum(int(r.get("null_tests", 0)) for r in ctl)
out.append(f"- **H_R5** controls (new estimator): {len(ctl)} unmarked decodes, accepted {acc}, extra-decoy null accepts {nacc}/{nt} (Wilson upper {100 * lab.wilson(nacc + acc, max(nt + len(ctl), 1))[1]:.2f}%) -> **{'supported' if acc + nacc == 0 else 'NOT supported'}**")
to = [r["t_s"] for r in geo if r["estimator"] == "old"]; tn_ = [r["t_s"] for r in geo if r["estimator"] == "new"]
ratio = float(np.median(tn_) / np.median(to)) if to and tn_ else float("nan")
out.append(f"- **H_R6** median decode wall time old {np.median(to):.1f} s, new {np.median(tn_):.1f} s, ratio {ratio:.2f} (<= 1.3) -> **{'supported' if ratio <= 1.3 else 'NOT supported'}** (wall time under shared-CPU load, indicative only)")
fl = [(k[0], k[1], k[3]) for k in keys if k[2] == "K12_a0.6" and not idx[k + ("new",)]]
out.append(f"\nK12_a0.6 failures with the new estimator (source, start, transform): {fl}")
nb = [(k[0], k[1], k[2], k[3]) for k in keys if idx[k + ("old",)] and not idx[k + ("new",)]]
out.append(f"Cells the old estimator recovered and the new one lost: {nb}")
S["verdicts"] = {"H_R1": bool(v1), "H_R2": bool(b >= c + 4), "H_R3": v3, "H_R5": acc + nacc == 0, "ratio": ratio}
if errs: out.append("\n## Errors\n" + "\n".join(f"- {r.get('source')}@{r.get('start')} {r.get('arm')} {r.get('transform', r.get('stage'))}: {str(r.get('error'))[:120]}" for r in errs[:30]))
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(out) + "\n"); json.dump(S, open(os.path.join(HERE, "summary.json"), "w"), indent=1, default=str)
print("\n".join(out))
