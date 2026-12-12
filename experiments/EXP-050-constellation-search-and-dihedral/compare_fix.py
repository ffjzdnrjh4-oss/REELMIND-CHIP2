#!/usr/bin/env python3
"""EXP-050 post-hoc sensitivity: rows of the pre-registered run vs the re-run after the float64 fix of geometry._spectrum_snr (sources car, pbc, fruit).
Usage: python3 compare_fix.py /path/to/results_fix.jsonl"""
import json, sys, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
def load(p): return [json.loads(l) for l in open(p) if l.strip()]
old, new = load(os.path.join(HERE, "results.jsonl")), load(sys.argv[1])
srcs = {r["source"] for r in new if "source" in r}
def key(r): return (r["source"], r["start"], r["arm"], r.get("transform"), r.get("config"), r.get("kind"), r.get("route"))
def cells(rows, kind, cfg=None):
    return {(r["source"], r["start"], r["arm"], r["transform"]): r for r in rows if r.get("kind") == kind and r.get("source") in srcs and (cfg is None or r.get("config") == cfg)}
out = []
for cfg in ("c24", "c128", "c128h"):
    o, n = cells(old, "geo", cfg), cells(new, "geo", cfg)
    ks = sorted(set(o) & set(n)); oh = sum(o[k]["closed_hit"] for k in ks); nh = sum(n[k]["closed_hit"] for k in ks)
    gained = [k for k in ks if n[k]["closed_hit"] and not o[k]["closed_hit"]]; lost = [k for k in ks if o[k]["closed_hit"] and not n[k]["closed_hit"]]
    rc = collections.Counter((o[k].get("route"), n[k].get("route")) for k in ks if o[k].get("route") != n[k].get("route"))
    out.append(f"{cfg}: cells {len(ks)}; old {oh}, new {nh}; gained {len(gained)} {gained}; lost {len(lost)} {lost}; route changes {dict(rc)}")
o, n = cells(old, "dih"), cells(new, "dih")
ks = sorted(set(o) & set(n)); out.append(f"dihedral: cells {len(ks)}; old hits {sum(o[k]['closed_hit'] for k in ks)}, new {sum(n[k]['closed_hit'] for k in ks)}")
for route in ("pilot", "dihedral"):
    oc = [r for r in old if r.get("kind") == "control" and r.get("route") == route and r.get("source") in srcs]; nc = [r for r in new if r.get("kind") == "control" and r.get("route") == route]
    out.append(f"controls {route}: old {len(oc)} files, accepted {sum(r['accepted'] for r in oc)}, sync {sum(bool(r['sync']) for r in oc if r['sync'] is not None)}, null_accepts {sum(r['null_accepts'] for r in oc)}; "
               f"new {len(nc)} files, accepted {sum(r['accepted'] for r in nc)}, sync {sum(bool(r['sync']) for r in nc if r['sync'] is not None)}, null_accepts {sum(r['null_accepts'] for r in nc)}")
print("\n".join(out))
