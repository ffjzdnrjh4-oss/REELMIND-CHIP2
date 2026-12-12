#!/usr/bin/env python3
"""EXP-033b: pools the unaffected rows of EXP-033 (cockatoo@5 excluded; experiments/ERRATA-cockatoo-seek.md) with the clean re-run of cockatoo@5 (results_clean_cockatoo.jsonl).
python3 analyze_clean.py -> results-table-clean.md"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
from reelmind_chip import lab
CFG = json.load(open(os.path.join(HERE, "config.json"))); ARMS = [a["name"] for a in CFG["arms"]]; CORE = CFG["core_set"]
os.environ["REELMIND_EXCLUDE"] = "cockatoo:5"; orig = lab.load_rows(os.path.join(HERE, "results.jsonl")); del os.environ["REELMIND_EXCLUDE"]
clean = lab.load_rows(os.path.join(HERE, "results_clean_cockatoo.jsonl"))
def sel(rows, arm, tl): return [r for r in rows if r.get("kind") == "decode" and r["arm"] == arm and r["transform"] in tl]
def f(rs, k): s = sum(1 for r in rs if r.get(k)); return f"{s}/{len(rs)}"
out = ["# EXP-033b — clean re-run of cockatoo@5 pooled with the unaffected EXP-033 rows (auto-generated)\n", "Core set: " + ", ".join(CORE) + "\n", "| arm | original rows without cockatoo@5: exact / closed | clean cockatoo@5: exact / closed | pooled: exact / closed |\n|---|---|---|---|"]
S = {}
for a in ARMS:
    o, c = sel(orig, a, CORE), sel(clean, a, CORE); p = o + c
    out.append(f"| {a} | {f(o, 'exact')} / {f(o, 'closed_hit')} | {f(c, 'exact')} / {f(c, 'closed_hit')} | {f(p, 'exact')} / {f(p, 'closed_hit')} |"); S[a] = {"orig": [sum(1 for r in o if r.get('exact')), len(o)], "clean": [sum(1 for r in c if r.get('exact')), len(c)], "pooled": [sum(1 for r in p if r.get('exact')), len(p)]}
ctl = [r for r in clean if r.get("kind") == "control"]
acc = sum(1 for r in ctl if r.get("accepted") or r.get("cs_accepted")); na = sum(r.get("null_accepts", 0) for r in ctl); nt = sum(r.get("null_tests", 0) for r in ctl)
out.append(f"\nControls in the clean rows: {len(ctl)} unmarked decodes, accepted {acc}; extra-decoy null accepts {na}/{nt}.")
vis = [r for r in clean if r.get("kind") == "visibility"]
out.append("\nClean cockatoo@5 per-transform exact (pilot1.5): " + ", ".join(f"{r['transform']}={'1' if r.get('exact') else '0'}" for r in clean if r.get("kind") == "decode" and r["arm"] == "pilot1.5"))
out.append("\nVisibility proxies (clean cockatoo@5): " + "; ".join(f"{r['arm']}: " + ", ".join(f"{k}={v:.3g}" for k, v in r.items() if k.startswith(('psnr', 'wat', 'size')) and isinstance(v, (int, float))) for r in vis))
open(os.path.join(HERE, "results-table-clean.md"), "w").write("\n".join(out) + "\n"); json.dump(S, open(os.path.join(HERE, "summary-clean.json"), "w"), indent=1)
print("\n".join(out))
