#!/usr/bin/env python3
"""EXP-012 analysis (pre-registered in config.json)."""
import json, math, os
HERE = os.path.dirname(os.path.abspath(__file__)); CFG = json.load(open(os.path.join(HERE, "config.json")))
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))][1:]
out = {"tests": {}}


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0, c - h), 3), round(min(1, c + h), 3)]


def cnt(kind, **kw):
    s = [r for r in rows if r["kind"] == kind and all(r.get(k) == v for k, v in kw.items())]; return sum(bool(r["exact"]) for r in s), len(s)


per = {}
for tn in CFG["translation_transforms"]:
    per[tn] = {"search": "%d/%d" % cnt("marked_search", transform=tn), "nosearch": "%d/%d" % cnt("marked_nosearch", transform=tn)}
out["per_transform"] = per
k = sum(cnt("marked_search", transform=t)[0] for t in per); n = sum(cnt("marked_search", transform=t)[1] for t in per)
out["tests"]["H_A1"] = {"search_exact": f"{k}/{n}", "rate": round(k / n, 3), "wilson": wilson(k, n), "supported": bool(k / n >= 0.90)}
ex = [t for t in per if t not in ("crop_8x8", "pad_16x16")]
k2 = sum(cnt("marked_nosearch", transform=t)[0] for t in ex); n2 = sum(cnt("marked_nosearch", transform=t)[1] for t in ex)
out["tests"]["H_A2"] = {"nosearch_exact_unaligned": f"{k2}/{n2}", "rate": round(k2 / n2, 3), "supported": bool(k2 / n2 <= 0.10)}
for kind in ("sham_wrong_key", "control_unmarked"):
    s = [r for r in rows if r["kind"] == kind]; d = sum(r["detected"] for r in s); out["tests"][kind] = {"decodes": len(s), "false_detections": d, "wilson_upper": wilson(d, len(s))[1] if s else None}
out["tests"]["H_A3"] = {"supported": bool(out["tests"]["sham_wrong_key"]["false_detections"] == 0 and out["tests"]["control_unmarked"]["false_detections"] == 0)}
sc = {}
for e in CFG["scale_mismatch"]["epsilons"]:
    k3, n3 = cnt("scale_mismatch", epsilon=e); sc[str(e)] = f"{k3}/{n3}"
out["scale_mismatch_exact"] = sc
ok = [e for e in CFG["scale_mismatch"]["epsilons"] if cnt("scale_mismatch", epsilon=e)[0] / max(1, cnt("scale_mismatch", epsilon=e)[1]) >= 0.9]
out["tests"]["H_S1_largest_abs_eps_ge90pct"] = max([abs(e) for e in ok]) if ok else None
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1); print(json.dumps(out, indent=1))
