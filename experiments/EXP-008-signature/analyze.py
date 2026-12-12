#!/usr/bin/env python3
"""EXP-008 analysis (pre-registered in config.json)."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..")); sys.path.insert(0, ROOT)
from reelmind_chip import signature as S
CFG = json.load(open(os.path.join(HERE, "config.json"))); R = json.load(open(os.path.join(HERE, "results.json")))["segments"]
A = lambda x: np.array(x, dtype=np.uint8)


def auc(pos, neg):
    pos, neg = np.array(pos), np.array(neg)
    return float(np.mean([(p < n) + 0.5 * (p == n) for p in pos for n in neg]))


out = {"visual": {}, "audio": {}, "tests": {}}
for tn in CFG["visual_transforms"]:
    same = [S.hamming_mean(A(r["vt"][tn]), A(r["ref"])) for r in R]
    diff = [S.hamming_mean(A(R[i]["vt"][tn]), A(R[j]["ref"])) for i in range(12) for j in range(12) if i != j]
    eq = float(np.mean([S.content_id28(A(r["vt"][tn])) == S.content_id28(A(r["ref"])) for r in R]))
    out["visual"][tn] = {"same_mean": round(float(np.mean(same)), 4), "same_max": round(max(same), 4), "diff_mean": round(float(np.mean(diff)), 4), "diff_min": round(min(diff), 4), "auc": round(auc(same, diff), 4), "id28_equal_fraction": round(eq, 3)}
for t in [x["name"] for x in CFG["audio_transforms"]]:
    same = [S.audio_distance(A(r["at"][t]), A(r["aref"])) for r in R]
    diff = [S.audio_distance(A(R[i]["at"][t]), A(R[j]["aref"])) for i in range(12) for j in range(12) if i != j]
    out["audio"][t] = {"same_mean": round(float(np.mean(same)), 4), "same_max": round(max(same), 4), "diff_mean": round(float(np.mean(diff)), 4), "diff_min": round(min(diff), 4), "auc": round(auc(same, diff), 4)}
mk = [S.hamming_mean(A(r["marked"]), A(r["ref"])) for r in R]
out["tests"]["H_S1"] = {"min_auc": min(v["auc"] for v in out["visual"].values()), "supported": all(v["auc"] >= 0.95 for v in out["visual"].values())}
out["tests"]["H_S2"] = {"min_auc": min(v["auc"] for v in out["audio"].values()), "supported": all(v["auc"] >= 0.95 for v in out["audio"].values())}
out["tests"]["H_S3"] = {"marked_vs_unmarked_mean": round(float(np.mean(mk)), 4), "smallest_visual_same_mean": min(v["same_mean"] for v in out["visual"].values()), "supported": float(np.mean(mk)) <= min(v["same_mean"] for v in out["visual"].values())}
out["tests"]["H_S4"] = {t: v["id28_equal_fraction"] for t, v in out["visual"].items()}
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1); print(json.dumps(out, indent=1))
