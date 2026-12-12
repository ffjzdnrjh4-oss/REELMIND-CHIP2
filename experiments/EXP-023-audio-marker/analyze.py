#!/usr/bin/env python3
"""EXP-023 analysis (pre-registered in config.json)."""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); CFG = json.load(open(os.path.join(HERE, "config.json"))); D = CFG["design"]
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))][1:]
out = {"cells": {}, "snr": {}, "tests": {}}
for sdb in D["strength_db"]:
    q = [r for r in rows if r["kind"] == "marked" and r["strength_db"] == sdb and r["transform"] == "none"]
    out["snr"][str(sdb)] = round(float(np.mean([r["snr_db"] for r in q])), 2)
    out["cells"][str(sdb)] = {}
    for tn in D["transforms"]:
        m = [r for r in rows if r["kind"] == "marked" and r["strength_db"] == sdb and r["transform"] == tn]
        out["cells"][str(sdb)][tn] = f"{sum(r['exact'] for r in m)}/{len(m)}"
k = lambda s, t: int(out["cells"][str(s)][t].split("/")[0])
out["tests"]["H_A1"] = {"aac_128k": k(-16, "aac_128k"), "aac_48k": k(-16, "aac_48k"), "supported": bool(k(-16, "aac_128k") >= 8 and k(-16, "aac_48k") >= 8)}
out["tests"]["H_A2"] = {t: k(-16, t) for t in ("mp3_128k", "volume_0.5", "volume_2_clip", "trim_0.3s")}
out["tests"]["H_A2"]["supported"] = bool(all(v >= 7 for v in list(out["tests"]["H_A2"].values())))
weak = [s for s in D["strength_db"] if k(s, "aac_128k") >= 8 and k(s, "aac_48k") >= 8]
out["tests"]["H_A3_weakest_strength_ok"] = max(weak) if False else (min(weak) if weak else None)
for kind in ("control_unmarked", "sham_wrong_key"):
    s = [r for r in rows if r["kind"] == kind]; out["tests"][kind] = {"decodes": len(s), "false_detections": int(sum(r["detected"] for r in s))}
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1)
T = D["transforms"]; L = ["| strength | SNR dB | " + " | ".join(T) + " |", "|" + "---|" * (2 + len(T))]
for s in D["strength_db"]: L.append(f"| {s} dB | {out['snr'][str(s)]} | " + " | ".join(out["cells"][str(s)][t] for t in T) + " |")
open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L)); print(json.dumps(out["tests"], indent=1))
