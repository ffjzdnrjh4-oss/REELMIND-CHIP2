#!/usr/bin/env python3
"""EXP-052 analysis: python3 analyze.py (reads results*.jsonl; writes results-table.md, summary.json)."""
import glob, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
from reelmind_chip import lab
CFG = json.load(open(os.path.join(HERE, "config.json"))); TF = list(CFG["transforms"]); GEO = CFG["geometric_transforms"]; ARMS = [a["name"] for a in CFG["arms"]]
rows = []
for f in sorted(glob.glob(os.path.join(HERE, "results*.jsonl"))): rows += lab.load_rows(f)
errs = [r for r in rows if r.get("kind") == "error" or r.get("error")]
dec = [r for r in rows if r.get("kind") == "decode"]
pr = lambda k, n: f"{k}/{n} ({100 * k / max(n, 1):.0f}%, CI {100 * lab.wilson(k, n)[0]:.0f}-{100 * lab.wilson(k, n)[1]:.0f}%)"
out = [f"# EXP-052 results (auto-generated)\n\nrows {len(rows)}; decodes {len(dec)}; rows with errors {len(errs)}\n", "## Closed-set recovery per edit (5 sources per arm; blind exact in brackets)\n\n| edit | geometric | " + " | ".join(ARMS) + " |\n|---|---|" + "---|" * len(ARMS)]
S = {}
for tn in TF:
    cells = []
    for a in ARMS:
        g = [r for r in dec if r["arm"] == a and r["transform"] == tn]; k = sum(r["closed_hit"] for r in g); e = sum(r["exact"] for r in g); cells.append(f"{k}/{len(g)} [{e}]"); S[(a, tn)] = (k, len(g), e)
    out.append(f"| {tn} | {'yes' if tn in GEO else ''} | " + " | ".join(cells) + " |")
def pooled(a, tl, i=0):
    return sum(S[(a, t)][i] for t in tl if (a, t) in S), sum(S[(a, t)][1] for t in tl if (a, t) in S)
NG = [t for t in TF if t not in GEO]
b, n = pooled("base", NG); p_, n2 = pooled("K12_a0.6", NG)
out.append("\n## Hypotheses")
v = {}
v["H_Y1"] = n > 0 and b >= 0.9 * n; out.append(f"- **H_Y1** non-geometric edits, base: {pr(b, n)} (>= 90%) -> **{'supported' if v['H_Y1'] else 'NOT supported'}**")
v["H_Y2"] = n2 > 0 and (b / n - p_ / n2) <= 0.10; out.append(f"- **H_Y2** pilot arm K12_a0.6 non-geometric: {pr(p_, n2)} vs base {pr(b, n)}; loss {100 * (b / max(n, 1) - p_ / max(n2, 1)):.0f} pp (<= 10) -> **{'supported' if v['H_Y2'] else 'NOT supported'}**")
G3 = ["crop_zoom105", "bg_blur_916", "pip_75"]; gp, gn = pooled("K12_a0.6", G3); gb, gnb = pooled("base", G3)
v["H_Y3"] = gp >= 0.6 * gn and gb <= 0.2 * gnb; out.append(f"- **H_Y3** geometric edits (crop_zoom105, bg_blur_916, pip_75): pilot {pr(gp, gn)} (>= 60%), base {pr(gb, gnb)} (<= 20%) -> **{'supported' if v['H_Y3'] else 'NOT supported'}**")
out.append(f"- **H_Y4** descriptive: kenburns base {S[('base', 'kenburns')][0]}/{S[('base', 'kenburns')][1]}, pilot {S[('K12_a0.6', 'kenburns')][0]}/{S[('K12_a0.6', 'kenburns')][1]}; pip_75 base {S[('base', 'pip_75')][0]}/{S[('base', 'pip_75')][1]}, pilot {S[('K12_a0.6', 'pip_75')][0]}/{S[('K12_a0.6', 'pip_75')][1]}")
ctl = [r for r in rows if r.get("kind") == "control" and not r.get("error")]
acc = sum(bool(r.get("accepted")) for r in ctl); nacc = sum(int(r.get("null_accepts", 0)) for r in ctl); nt = sum(int(r.get("null_tests", 0)) for r in ctl)
v["H_Y5"] = acc + nacc == 0; out.append(f"- **H_Y5** controls: {len(ctl)} unmarked-through decodes, accepted {acc}, extra-decoy null accepts {nacc}/{nt} -> **{'supported' if v['H_Y5'] else 'NOT supported'}**")
e6 = sum(S[("base", t)][2] for t in ("intro_outro", "mid_insert")); n6 = sum(S[("base", t)][1] for t in ("intro_outro", "mid_insert"))
v["H_Y6"] = e6 >= 8 and n6 > 0; out.append(f"- **H_Y6** intro_outro + mid_insert, base blind exact: {e6}/{n6} (>= 8/10) -> **{'supported' if v['H_Y6'] else 'NOT supported'}**")
miss = [(r["arm"], r["source"], r["transform"]) for r in dec if not r["closed_hit"] and r["transform"] not in GEO]
out.append(f"\nNon-geometric cells not recovered: {miss}")
S2 = {f"{a}|{t}": list(v_) for (a, t), v_ in S.items()}; S2["verdicts"] = v
if errs: out.append("\n## Errors\n" + "\n".join(f"- {r.get('source')} {r.get('arm')} {r.get('transform', r.get('stage'))}: {str(r.get('error'))[:120]}" for r in errs[:30]))
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(out) + "\n"); json.dump(S2, open(os.path.join(HERE, "summary.json"), "w"), indent=1, default=str)
print("\n".join(out))
