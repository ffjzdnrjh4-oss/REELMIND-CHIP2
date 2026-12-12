#!/usr/bin/env python3
"""Analyse human 2AFC/ABX result files. usage: python3 analyze_human.py key.json result1.json [result2.json ...]
Each result file: {"participant": str, "device": str, "distance_cm": number, "answers": [{"trial": id, "choice": "left"|"right"|"A"|"B", "guess": bool, "rt_ms": int}]}."""
import json, math, sys
from math import comb


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def binom_p_one_sided(k, n):
    return sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n


def analyse(key, results):
    by_level = {}; catch = {"left": 0, "n": 0}
    kt = {t["id"]: t for t in key["trials"]}
    for res in results:
        for a in res["answers"]:
            t = kt[a["trial"]]
            if t["kind"] == "catch":
                catch["n"] += 1; catch["left"] += a["choice"] == "left"
            elif t["kind"] == "video2afc":
                L = by_level.setdefault(("video", t["level"]), [0, 0]); L[1] += 1; L[0] += a["choice"] == t["marked_side"]
            elif t["kind"] == "audio_abx":
                L = by_level.setdefault(("audio", t["level"]), [0, 0]); L[1] += 1; L[0] += a["choice"] == t["x_is"]
    out = []
    bias = catch["left"] / catch["n"] if catch["n"] else None
    for (mod, lvl), (k, n) in sorted(by_level.items()):
        lo, hi = wilson(k, n); p = binom_p_one_sided(k, n)
        if p <= 0.05:
            verdict = "DETECTED"
        elif hi <= 0.60 and (bias is None or 0.40 <= bias <= 0.60):
            verdict = "not detected (this setup)"
        else:
            verdict = "inconclusive"
        out.append({"modality": mod, "level": lvl, "correct": k, "n": n, "rate": k / n, "ci95": [lo, hi], "p_one_sided": p, "verdict": verdict})
    return out, bias, catch


if __name__ == "__main__":
    key = json.load(open(sys.argv[1])); res = [json.load(open(p)) for p in sys.argv[2:]]
    table, bias, catch = analyse(key, res)
    print(f"participants: {len(res)}; catch-trial 'left' share: {bias if bias is None else round(bias, 3)} (n={catch['n']})")
    for r in table:
        print(f"{r['modality']:5s} {r['level']:22s} {r['correct']:4d}/{r['n']:<4d} rate {r['rate']:.3f}  CI [{r['ci95'][0]:.3f},{r['ci95'][1]:.3f}]  p={r['p_one_sided']:.4f}  {r['verdict']}")
