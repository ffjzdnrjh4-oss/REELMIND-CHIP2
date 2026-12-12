#!/usr/bin/env python3
"""EXP-044 analysis: python3 analyze.py"""
import json, os, sys
from collections import defaultdict
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import numpy as np
from reelmind_chip import lab
CFG = json.load(open(os.path.join(HERE, "config.json")))
rows = lab.load_rows(os.path.join(HERE, "results.jsonl"))
p1 = [r for r in rows if r.get("part") == 1 and r.get("kind") == "decode"]; p2 = [r for r in rows if r.get("part") == 2]
wk = [r for r in rows if r.get("kind") == "control_wrongkey"]; un = [r for r in rows if r.get("kind") == "control_unmarked"]; ns = [r for r in rows if r.get("kind") == "null_scale"]
out, S = [], {}
pr = lambda k, n: f"{k}/{n} ({100 * k / max(n, 1):.0f}%)"
out.append(f"# EXP-044 results (auto-generated)\n\npart 1 cells {len(p1)}, part 2 cells {len(p2)}, wrong-key controls {len(wk)}, unmarked controls {len(un)}\n")
k_n, k_w = sum(r["narrow_ok"] for r in p1), sum(r["wide_ok"] for r in p1)
out.append(f"## Part 1 (untrimmed, 7 hosts x 3 levels x 4 codecs): narrow {pr(k_n, len(p1))}, wide {pr(k_w, len(p1))}")
out.append("\n| level | narrow | wide |\n|---|---|---|")
for L in CFG["part1_no_harm"]["levels_db"]:
    g = [r for r in p1 if r["level"] == L]; out.append(f"| {L} | {pr(sum(r['narrow_ok'] for r in g), len(g))} | {pr(sum(r['wide_ok'] for r in g), len(g))} |")
disc_n = [(r["host"], r["level"], r["codec"]) for r in p1 if r["narrow_ok"] and not r["wide_ok"]]; disc_w = [(r["host"], r["level"], r["codec"]) for r in p1 if r["wide_ok"] and not r["narrow_ok"]]
out.append(f"\nnarrow-only cells: {len(disc_n)} {disc_n}; wide-only cells: {len(disc_w)} {disc_w}")
out.append("\n## Part 2 (two copies, first `trim` seconds cut off before the codec): recovery by trim and level\n\n| trim s | level dB | narrow | wide |\n|---|---|---|---|")
for tr in CFG["part2_trimmed"]["trim_s"]:
    for L in CFG["part2_trimmed"]["levels_db"]:
        g = [r for r in p2 if r["trim"] == tr and r["level"] == L]; out.append(f"| {tr} | {L} | {pr(sum(r['narrow_ok'] for r in g), len(g))} | {pr(sum(r['wide_ok'] for r in g), len(g))} |")
h1 = [r for r in p2 if r["trim"] >= 2.5 and r["level"] in (-32, -38)]
a, b = sum(r["wide_ok"] for r in h1), sum(r["narrow_ok"] for r in h1)
out.append(f"\n## Hypotheses\n\n- **H_W1** trim >= 2.5 s at -32/-38 dB ({len(h1)} cells): wide {pr(a, len(h1))} (>= 80%), narrow {pr(b, len(h1))} (<= 25%) -> **{'supported' if h1 and a / len(h1) >= 0.8 and b / len(h1) <= 0.25 else 'NOT supported'}**")
out.append(f"- **H_W2** no harm: wide {k_w} vs narrow {k_n} of {len(p1)} (wide >= narrow - 2) -> **{'supported' if k_w >= k_n - 2 else 'NOT supported'}**")
fd = sum(r["wide_det"] for r in wk + un); nfd = sum(r["narrow_det"] for r in wk + un)
ratios = defaultdict(list)
for r in ns:
    for v in ("narrow", "wide"):
        if r.get(f"{v}_true_rms") and r.get(f"{v}_decoy_rms"): ratios[v].append(r[f"{v}_true_rms"] / r[f"{v}_decoy_rms"])
rm = {v: float(np.sqrt(np.mean(np.square(x)))) if x else float("nan") for v, x in ratios.items()}
okr = all(0.9 <= rm.get(v, 0) <= 1.1 for v in ("narrow", "wide"))
out.append(f"- **H_W3** controls: wide false detections {fd}/{len(wk) + len(un)} (narrow {nfd}); true-key/decoy z-rms ratio on unmarked: narrow {rm.get('narrow', float('nan')):.2f}, wide {rm.get('wide', float('nan')):.2f} (0.9-1.1 required) -> **{'supported' if fd == 0 and okr else 'NOT supported'}**")
allr = p1 + p2; tn = np.median([r["narrow_t"] for r in allr]); tw = np.median([r["wide_t"] for r in allr])
out.append(f"- **H_W4** median decode time: narrow {tn:.1f} s, wide {tw:.1f} s (ratio {tw / tn:.2f}; <= 2) -> **{'supported' if tw <= 2 * tn else 'NOT supported'}**")
wrong = sum(r.get("wide_wrong_id", False) or r.get("narrow_wrong_id", False) for r in rows)
out.append(f"- wrong-id valid decodes (either variant): {wrong}")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(out) + "\n"); json.dump({"part1": [k_n, k_w, len(p1)], "h1": [a, b, len(h1)], "ratios": rm, "false_det": [fd, nfd], "time": [tn, tw]}, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
print("\n".join(out))
