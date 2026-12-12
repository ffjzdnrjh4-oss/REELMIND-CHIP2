#!/usr/bin/env python3
"""EXP-050 analysis: python3 analyze.py (reads results*.jsonl; writes results-table.md, summary.json)."""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import numpy as np
from reelmind_chip import lab
CFG = json.load(open(os.path.join(HERE, "config.json"))); ARMS = [a["name"] for a in CFG["arms"]]; TF = CFG["transforms"]
CORE = ["hflip", "rot180", "rot90", "rot_p2", "rot_m5", "scale0.8_pad", "zoom1.25", "crop916", "screen_record"]; HARD = ["rot3_s0.9_crf30", "mirror_s0.75_crf33"]
CFGS = ["c24", "c128", "c128h"]
rows = []
for f in sorted(glob.glob(os.path.join(HERE, "results*.jsonl"))): rows += lab.load_rows(f)
errs = [r for r in rows if r.get("kind") == "error" or r.get("error") or r.get("config") == "error"]
geo = [r for r in rows if r.get("kind") == "geo" and r.get("config") in CFGS]; dih = [r for r in rows if r.get("kind") == "dih"]; q = [r for r in rows if r.get("kind") == "quality"]
pr = lambda k, n: f"{k}/{n} ({100 * k / max(n, 1):.0f}%, CI {100 * lab.wilson(k, n)[0]:.0f}-{100 * lab.wilson(k, n)[1]:.0f}%)"
out = [f"# EXP-050 results (auto-generated)\n\nrows {len(rows)}; pilot-arm decodes {len(geo)}; dihedral decodes {len(dih)}; harness errors {len(errs)}\n"]
S = {}
hit = {}
for r in geo: hit[(r["source"], r["start"], r["arm"], r["transform"], r["config"])] = bool(r["closed_hit"])
dh = {(r["source"], r["start"], r["arm"], r["transform"]): bool(r["closed_hit"]) for r in dih}
keys = sorted({k[:4] for k in hit if all((k[:4] + (c,)) in hit for c in CFGS)})
def stat(sel, ca, cb):
    ka = sum(hit[k + (ca,)] for k in sel); kb = sum(hit[k + (cb,)] for k in sel)
    b = sum(1 for k in sel if hit[k + (cb,)] and not hit[k + (ca,)]); c = sum(1 for k in sel if hit[k + (ca,)] and not hit[k + (cb,)])
    return ka, kb, b, c, lab.mcnemar_exact(b, c), len(sel)
out.append("## Closed-set hit by estimator config (pilot arms, all transforms; paired)\n\n| arm | n | c24 | c128 | c128h | c128 vs c24 (new/old-only, p) | c128h vs c128 (new/old-only, p) |\n|---|---|---|---|---|---|---|")
for a in ARMS:
    sel = [k for k in keys if k[2] == a]
    s1 = stat(sel, "c24", "c128"); s2 = stat(sel, "c128", "c128h"); out.append(f"| {a} | {len(sel)} | {s1[0]} | {s1[1]} | {s2[1]} | {s1[2]}/{s1[3]}, p={s1[4]:.3g} | {s2[2]}/{s2[3]}, p={s2[4]:.3g} |"); S[a] = {"c24": s1[0], "c128": s1[1], "c128h": s2[1], "n": len(sel), "u": [s1[2], s1[3]], "h": [s2[2], s2[3]]}
s1 = stat(keys, "c24", "c128"); s2 = stat(keys, "c128", "c128h")
out.append(f"| **pooled** | {len(keys)} | {s1[0]} | {s1[1]} | {s2[1]} | {s1[2]}/{s1[3]}, p={s1[4]:.3g} | {s2[2]}/{s2[3]}, p={s2[4]:.3g} |"); S["pooled"] = {"c24": s1[0], "c128": s1[1], "c128h": s2[1], "n": len(keys), "u": [s1[2], s1[3]], "h": [s2[2], s2[3]]}
out.append("\n## Core set (crop916 only where width >= 1000) and hard set, c128h, and the final route (c128h, else dihedral)\n\n| arm | core c24 | core c128h | core final | hard c24 | hard c128h | hard final | mean Watson D | dD | size x | dSize |\n|---|---|---|---|---|---|---|---|---|---|---|")
base_q = [r for r in q if r["arm"] == "base"]; bD = np.mean([r["vis_watson_D_mean"] for r in base_q]) if base_q else float("nan"); bS = np.mean([r["size_ratio"] for r in base_q]) if base_q else float("nan")
final = lambda k: hit[k + ("c128h",)] or dh.get(k, False)
for a in ARMS:
    cs = [k for k in keys if k[2] == a and k[3] in CORE]; hs = [k for k in keys if k[2] == a and k[3] in HARD]
    qa = [r for r in q if r["arm"] == a]; D = np.mean([r["vis_watson_D_mean"] for r in qa]); Sz = np.mean([r["size_ratio"] for r in qa])
    c24 = sum(hit[k + ("c24",)] for k in cs); c128h = sum(hit[k + ("c128h",)] for k in cs); cf = sum(final(k) for k in cs)
    h24 = sum(hit[k + ("c24",)] for k in hs); h128h = sum(hit[k + ("c128h",)] for k in hs); hf = sum(final(k) for k in hs)
    out.append(f"| {a} | {pr(c24, len(cs))} | {pr(c128h, len(cs))} | {pr(cf, len(cs))} | {h24}/{len(hs)} | {h128h}/{len(hs)} | {hf}/{len(hs)} | {D:.2f} | {100 * (D / bD - 1):+.0f}% | {Sz:.2f} | {100 * (Sz / bS - 1):+.0f}% |")
    S[a].update({"core": [c24, c128h, cf, len(cs)], "hard": [h24, h128h, hf, len(hs)], "dD": 100 * (D / bD - 1), "dSize": 100 * (Sz / bS - 1)})
out.append(f"\nbase arm (no pilots): Watson D {bD:.2f}, size ratio {bS:.2f}")
out.append("\n## Per transform (closed-set hit c24 -> c128h -> final route, both pilot arms summed)\n\n| transform | " + " | ".join(ARMS) + " |\n|---|" + "---|" * len(ARMS))
for tn in TF:
    cells = []
    for a in ARMS:
        sel = [k for k in keys if k[2] == a and k[3] == tn]
        cells.append(f"{sum(hit[k + ('c24',)] for k in sel)} -> {sum(hit[k + ('c128h',)] for k in sel)} -> {sum(final(k) for k in sel)} /{len(sel)}")
    out.append(f"| {tn} | " + " | ".join(cells) + " |")
out.append("\n## Pilot-free dihedral route on the base arm (alpha 8, no pilots in the file)\n\n| transform | closed-set hit | op chosen (counts) |\n|---|---|---|")
bk = {tn: [(k, v) for k, v in dh.items() if k[2] == "base" and k[3] == tn] for tn in TF}
for tn in TF:
    v = bk[tn]; ops = {}
    for r in dih:
        if r["arm"] == "base" and r["transform"] == tn and r["closed_hit"]: ops[r["op"]] = ops.get(r["op"], 0) + 1
    out.append(f"| {tn} | {sum(x for _, x in v)}/{len(v)} | {ops} |")
fl_tn = ["hflip", "rot180", "rot90", "mirror_s0.75_crf33"]
bsel = [(k, v) for tn in fl_tn for k, v in bk[tn]]; kb_ = sum(v for _, v in bsel)
out.append("\n## Dihedral route on the pilot-arm cells that c128h does not recover\n\n| transform | cells failed by c128h (both arms) | recovered by the dihedral route |\n|---|---|---|")
for tn in TF:
    fk = [k for k in keys if k[3] == tn and not hit[k + ("c128h",)]]
    out.append(f"| {tn} | {len(fk)} | {sum(dh.get(k, False) for k in fk)} |")
out.append("\n## Hypotheses")
v1 = S["pooled"]["c128"] >= S["pooled"]["c24"] - 2 and all(S[a]["c128"] >= S[a]["c24"] - 2 for a in ARMS)
out.append(f"- **H_U1** no harm of N=128: pooled c128 {S['pooled']['c128']} vs c24 {S['pooled']['c24']} of {S['pooled']['n']}; per arm " + ", ".join(f"{a} {S[a]['c128']} vs {S[a]['c24']}" for a in ARMS) + f" -> **{'supported' if v1 else 'NOT supported'}**")
gain = S["pooled"]["c128h"] - S["pooled"]["c128"]; lost = S["pooled"]["h"][1]
out.append(f"- **H_U2** constellation search: c128h {S['pooled']['c128h']} vs c128 {S['pooled']['c128']} (+{gain}, needs >= +5; cells lost {lost}), exact McNemar p = {lab.mcnemar_exact(*S['pooled']['h']):.3g} -> **{'supported' if gain >= 5 else 'NOT supported'}**")
mk = [k for k in keys if k[3] == "mirror_s0.75_crf33" and not hit[k + ("c128h",)]]; mrec = sum(dh.get(k, False) for k in mk)
out.append(f"- **H_U3** dihedral route on mirror_s0.75_crf33 cells that c128h fails: {mrec} of {len(mk)} recovered (needs >= 8) -> **{'supported' if mrec >= 8 else 'NOT supported'}**")
n4 = len(bsel); r4 = kb_ / n4 if n4 else float("nan"); v4 = "supported" if n4 and r4 >= 0.9 else ("FALSIFIED" if n4 and r4 < 0.75 else "not supported (between thresholds)")
out.append(f"- **H_U4** pilot-free flips (base arm, dihedral): {pr(kb_, n4)} over hflip, rot180, rot90, mirror_s0.75_crf33 (>= 90%; falsified < 75%) -> **{v4}**")
ctl = [r for r in rows if r.get("kind") == "control" and not r.get("error")]
acc = sum(bool(r.get("accepted")) for r in ctl); nacc = sum(int(r.get("null_accepts", 0)) for r in ctl); nt = sum(int(r.get("null_tests", 0)) for r in ctl)
cp = [r for r in ctl if r.get("route") == "pilot"]; sy = sum(bool(r.get("sync")) for r in cp)
out.append(f"- **H_U5** controls: {len(ctl)} unmarked decodes ({len(cp)} pilot route, {len(ctl) - len(cp)} dihedral route), accepted {acc}, extra-decoy null accepts {nacc}/{nt} (Wilson upper {100 * lab.wilson(nacc + acc, max(nt + len(ctl), 1))[1]:.2f}%); pilot route reported `sync` on {sy}/{len(cp)} unmarked files -> **{'supported' if acc + nacc == 0 else 'NOT supported'}**")
def med(c): 
    v = [r["t_est"] + r["t_dec"] for r in geo if r["config"] == c and r.get("t_dec") is not None]; return float(np.median(v)) if v else float("nan")
ratio = med("c128h") / med("c24")
out.append(f"- **H_U6** median (estimate + decode) wall time c24 {med('c24'):.1f} s, c128 {med('c128'):.1f} s, c128h {med('c128h'):.1f} s; c128h/c24 = {ratio:.2f} (<= 1.3) -> **{'supported' if ratio <= 1.3 else 'NOT supported'}** (shared-CPU wall time, indicative only; dihedral route median {np.median([r['t_s'] for r in dih]):.1f} s)")
dg = [k for k in keys if k[0] == "classroom" and k[1] == 4 and k[3] == "screen_record"]
out.append(f"- **H_U7** classroom@4 screen_record: c24 {sum(hit[k + ('c24',)] for k in dg)}/{len(dg)}, c128 {sum(hit[k + ('c128',)] for k in dg)}/{len(dg)}, c128h {sum(hit[k + ('c128h',)] for k in dg)}/{len(dg)} (needs c128 2/2) -> **{'supported' if len(dg) == len(ARMS) and all(hit[k + ('c128',)] for k in dg) else 'NOT supported'}**")
n128 = v1 and acc + nacc == 0 and ratio <= 1.3; hough = gain >= 5 and acc + nacc == 0
out.append(f"\n**Decision by the pre-registered rule:** N_LOCAL_MAXIMA = {128 if n128 else 24}; constellation-search fallback {'enabled' if hough else 'disabled'} by default; dihedral route stays opt-in (--dihedral)" + ("; H_U3/H_U4 hold: document the pilot-free flip route as the recommended answer to mirror / 90-degree rotation" if (mrec >= 8 and r4 >= 0.9) else ""))
for a in ARMS:
    fl = [(k[0], k[1], k[3]) for k in keys if k[2] == a and not final(k)]
    out.append(f"\n{a}: cells not recovered by the final route ({len(fl)}): {fl}")
nb = [(k[0], k[1], k[2], k[3]) for k in keys if hit[k + ("c24",)] and not hit[k + ("c128h",)]]
out.append(f"\nCells c24 recovered and c128h lost: {nb}")
S["verdicts"] = {"H_U1": bool(v1), "H_U2": bool(gain >= 5), "H_U3": bool(mrec >= 8), "H_U4": v4, "H_U5": acc + nacc == 0, "H_U6": bool(ratio <= 1.3), "ratio": ratio, "adopt_n128": bool(n128), "adopt_hough": bool(hough)}
if errs: out.append("\n## Errors\n" + "\n".join(f"- {r.get('source')}@{r.get('start')} {r.get('arm')} {r.get('transform', r.get('stage'))}: {str(r.get('error'))[:120]}" for r in errs[:30]))
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(out) + "\n"); json.dump(S, open(os.path.join(HERE, "summary.json"), "w"), indent=1, default=str)
print("\n".join(out))
