#!/usr/bin/env python3
"""EXP-033: one of the 24 jobs (user@22, arm pilot1.0) was lost when its worker was killed by the kernel (out of memory, ~12 GB) in the first
run. This script re-runs exactly that job, in ONE process with an address-space cap (6 GB) and a traceback printed for any decode failure, appends the
rows to results.jsonl with kind-compatible fields and writes a note about what happened to rerun.json."""
import json, os, resource, sys, time, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import run as R
lim = 6 * 1024 ** 3; resource.setrlimit(resource.RLIMIT_AS, (lim, lim))
orig = R.decode_arm
def logged(arm, tf, p, canvas, bits, ids):
    t = time.time()
    try:
        out = orig(arm, tf, p, canvas, bits, ids); print(f"  ok {os.path.basename(tf)} {time.time() - t:.0f}s exact={out.get('exact')} closed={out.get('closed_hit')} sync={out.get('sync')}", flush=True); return out
    except BaseException:
        print("  EXC in", os.path.basename(tf)); traceback.print_exc(); raise
R.decode_arm = logged
if __name__ == "__main__":
    job = [j for j in R.build_jobs() if j["src"] == "user" and j["start"] == 22 and j["arm"]["name"] == "pilot1.0"][0]
    t0 = time.time(); rows = R.job(job)
    with open(os.path.join(HERE, "results.jsonl"), "a") as f:
        for r in rows: f.write(json.dumps(r, default=R.lab._js) + "\n")
    json.dump({"rerun_job": "user@22 pilot1.0", "rows": len(rows), "seconds": round(time.time() - t0), "memory_cap_gb": 6, "errors": [r for r in rows if r.get("error")]}, open(os.path.join(HERE, "rerun.json"), "w"), indent=1, default=R.lab._js)
    print("rerun done", len(rows), round(time.time() - t0), "s")
