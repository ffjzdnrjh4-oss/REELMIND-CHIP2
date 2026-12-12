#!/usr/bin/env python3
"""EXP-005 analysis (pre-registered in config.json)."""
import json, math, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CFG = json.load(open(os.path.join(HERE, "config.json")))
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))][1:]


def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0, c - h), min(1, c + h)


out = {"contents": {}, "tests": {}, "controls": {}}
for al in CFG["alphas"]:
    for c in CFG["contents"]:
        m = [r for r in rows if r["kind"] == "marked" and r["content"] == c and r["alpha"] == al]
        q = [r for r in rows if r["kind"] == "quality" and r["content"] == c and r["alpha"] == al]
        k = sum(r["exact"] for r in m); lo, hi = wilson(k, len(m))
        per = {}
        for r in m: per.setdefault(r["transform"], []).append(r["exact"])
        out["contents"][f"a{al}|{c}"] = {"exact": f"{k}/{len(m)}", "wilson": [round(lo, 2), round(hi, 2)], "per_transform": {t: f"{sum(v)}/{len(v)}" for t, v in per.items()},
                                         "mean_ber": round(float(np.mean([r["ber"] for r in m])), 4), "psnr_y": round(float(np.mean([r["psnr_y_export"] for r in q])), 2),
                                         "ssim_y": round(float(np.mean([r["ssim_y_export"] for r in q])), 4), "size": round(float(np.mean([r["size_ratio"] for r in q])), 3)}
ok = [c for c in CFG["contents"] if int(out["contents"][f"a8|{c}"]["exact"].split("/")[0]) >= 11]
out["tests"]["H_G1"] = {"contents_meeting_ge_11_of_12": ok, "n": len(ok), "supported": len(ok) >= 6}
out["tests"]["H_G2"] = {c: {"ssim_y": out["contents"][f"a8|{c}"]["ssim_y"], "ge_0.95": out["contents"][f"a8|{c}"]["ssim_y"] >= 0.95} for c in CFG["contents"]}
for kind in ("control_unmarked", "sham_wrong_key"):
    s = [r for r in rows if r["kind"] == kind]; k = sum(r["detected"] for r in s); out["controls"][kind] = {"decodes": len(s), "false_detections": k, "wilson_upper": round(wilson(k, len(s))[1], 4)}
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
L = ["| alpha | content | exact (12) | per transform | BER | PSNR_Y | SSIM_Y | size× |", "|---|---|---|---|---|---|---|---|"]
for al in CFG["alphas"]:
    for c in CFG["contents"]:
        e = out["contents"][f"a{al}|{c}"]; L.append(f"| {al} | {c} | {e['exact']} | " + ", ".join(f"{t}:{v}" for t, v in e["per_transform"].items()) + f" | {e['mean_ber']} | {e['psnr_y']} | {e['ssim_y']} | {e['size']} |")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L)); print(json.dumps({"tests": out["tests"], "controls": out["controls"]}, indent=1))
