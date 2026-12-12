#!/usr/bin/env python3
"""EXP-009: Monte-Carlo null false-positive rate. usage: python3 run.py [--trials N] ; writes results.json"""
import argparse, json, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import fec, payload
CFG = json.load(open(os.path.join(HERE, "config.json")))
ap = argparse.ArgumentParser(); ap.add_argument("--trials", type=int, default=CFG["trials"]); ap.add_argument("--workers", type=int, default=4); a = ap.parse_args()


def work(args):
    seed, n = args
    rng = np.random.default_rng(seed); hits = 0; done = 0
    while done < n:
        b = min(CFG["batch"], n - done)
        bits = fec.decode_soft_batch(rng.normal(0, 1, (b, 108)))
        ver = (bits[:, :4] @ np.array([8, 4, 2, 1])) == payload.VERSION       # CRC only checked on rows with version == 1 (others cannot be detections)
        for r in bits[ver]:
            if payload.unpack(r)["crc_ok"]: hits += 1
        done += b
    return hits, done


def pois_ci(k, alpha=0.05):
    from math import exp
    def cdf(k, m): return sum(exp(-m) * m ** i / math.factorial(i) for i in range(k + 1))
    lo = 0.0 if k == 0 else next(m / 100 for m in range(0, 100000) if 1 - cdf(k - 1, m / 100) >= alpha / 2)
    hi = next(m / 100 for m in range(0, 100000) if cdf(k, m / 100) <= alpha / 2)
    return lo, hi


if __name__ == "__main__":
    from multiprocessing import Pool
    t0 = time.time(); per = a.trials // a.workers
    with Pool(a.workers) as pool: parts = pool.map(work, [(CFG["seed"] + i, per) for i in range(a.workers)])
    hits = sum(p[0] for p in parts); done = sum(p[1] for p in parts); p = hits / done
    lo, hi = pois_ci(hits)
    res = {"trials": done, "hits": hits, "rate": p, "expected_hits_if_uniform": done * 2.0 ** -20, "poisson95_count": [lo, hi], "rate95": [lo / done, hi / done], "seconds": round(time.time() - t0), "per_worker_hits": [x[0] for x in parts]}
    pm = p if hits else hi / done
    res["multiplicity_using_" + ("observed_rate" if hits else "poisson_upper_bound")] = {K: 1 - (1 - pm) ** K for K in (1, 64, 576)}
    json.dump(res, open(os.path.join(HERE, "results.json"), "w"), indent=1); print(json.dumps(res, indent=1))
