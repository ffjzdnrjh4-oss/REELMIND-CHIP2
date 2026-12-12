#!/usr/bin/env python3
"""EXP-015 analysis (pre-registered in config.json)."""
import json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CFG = json.load(open(os.path.join(HERE, "config.json"))); D = CFG["design"]
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))][1:]
TR = D["heldout_transforms"]; out = {"units": {}, "tests": {}}


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)


def mcnemar_exact(b, c):
    n = b + c
    if n == 0: return 1.0
    k = min(b, c); return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


at = {(r["content"], r["trial"]): r for r in rows if r["kind"] == "autotune"}
ok = [u for u, r in at.items() if r["status"] == "ok"]; unsafe = [u for u, r in at.items() if r["status"] != "ok"]
out["markable_units"], out["unsafe_units"] = len(ok), len(unsafe)
out["by_content"] = {}
for c in D["contents"]:
    us = [u for u in at if u[0] == c]
    out["by_content"][c] = {"ok": sum(at[u]["status"] == "ok" for u in us), "unsafe": sum(at[u]["status"] != "ok" for u in us),
                            "first_pass": [f"{at[u]['first_pass']['alpha']:g}/{at[u]['first_pass']['floor']:g}" if at[u]["first_pass"] else None for u in us]}


def exact(arm, units):
    d = {}
    for r in rows:
        if r["kind"] == "marked" and r.get("arm") == arm and (r["content"], r["trial"]) in units: d[(r["content"], r["trial"], r["transform"])] = int(r["exact"])
    return d


okset, unset = set(ok), set(unsafe)
res = {}
for arm in ("fixed", "autotune"):
    e = exact(arm, okset); n = len(e); k = sum(e.values()); res[arm] = {"k": k, "n": n, "rate": round(k / n, 3) if n else None, "wilson": [round(x, 3) for x in wilson(k, n)] if n else None}
    q = [r for r in rows if r["kind"] == "quality" and r.get("arm") == arm and (r["content"], r["trial"]) in okset]
    if q: res[arm].update(ssim_y=round(float(np.mean([r["ssim_y"] for r in q])), 4), psnr_y=round(float(np.mean([r["psnr_y"] for r in q])), 2), size=round(float(np.mean([r["size_ratio"] for r in q])), 3))
out["markable_pooled"] = res
fx, au = exact("fixed", okset), exact("autotune", okset)
b = sum(1 for k in fx if au[k] and not fx[k]); c = sum(1 for k in fx if fx[k] and not au[k])
if res["autotune"]["n"]:
    out["tests"]["H_L1"] = {"autotune_rate": res["autotune"]["rate"], "fixed_rate": res["fixed"]["rate"], "autotune_only": b, "fixed_only": c, "mcnemar_p": round(mcnemar_exact(b, c), 4), "supported": bool(res["autotune"]["rate"] >= 0.90 and res["autotune"]["rate"] >= res["fixed"]["rate"] - 0.05)}
real = {u for u in okset if u[0].startswith("real_")}
alphas = [at[u]["chosen"]["alpha"] for u in real]
sf = [r["ssim_y"] for r in rows if r["kind"] == "quality" and r.get("arm") == "fixed" and (r["content"], r["trial"]) in real]
sa = [r["ssim_y"] for r in rows if r["kind"] == "quality" and r.get("arm") == "autotune" and (r["content"], r["trial"]) in real]
if alphas and sf and sa:
    out["tests"]["H_L2"] = {"mean_chosen_alpha_real": round(float(np.mean(alphas)), 2), "ssim_fixed_real": round(float(np.mean(sf)), 4), "ssim_autotune_real": round(float(np.mean(sa)), 4), "supported": bool(np.mean(alphas) <= 6 and np.mean(sa) - np.mean(sf) >= 0.003)}
fu = exact("fixed", unset); ku = sum(fu.values())
out["tests"]["H_L3"] = {"unsafe_units": len(unsafe), "fixed_recovery_on_unsafe": f"{ku}/{len(fu)}", "supported": (bool(ku / len(fu) <= 0.5) if fu else None)}
out["tests"]["fixed_on_all_units"] = {c: f"{sum(v for k, v in exact('fixed', set(at)).items() if k[0] == c)}/{sum(1 for k in exact('fixed', set(at)) if k[0] == c)}" for c in D["contents"]}
for kind in ("control_unmarked", "sham_wrong_key"):
    s = [r for r in rows if r["kind"] == kind]; n = sum(r["detected"] for r in s); out["tests"][kind] = {"decodes": len(s), "false_detections": n, "wilson_upper": round(wilson(n, len(s))[1], 4) if s else None}
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1); print(json.dumps(out, indent=1))
