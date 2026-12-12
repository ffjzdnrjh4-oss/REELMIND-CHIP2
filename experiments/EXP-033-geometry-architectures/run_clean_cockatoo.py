#!/usr/bin/env python3
"""EXP-033b: clean re-run of the four arms on cockatoo@5 (the EXP-033 excerpt corrupted by input-side seeking; experiments/ERRATA-cockatoo-seek.md).
Same code and parameters as EXP-033 (with the post-run geometry guard), new content id/key. Rows -> results_clean_cockatoo.jsonl."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import run as R
if __name__ == "__main__":
    rng = np.random.default_rng(3305); jobs = []; cid = int(rng.integers(0, 1 << 28))
    for arm in R.CFG["arms"]:
        jobs.append(dict(src="cockatoo", start=5, canvas=R.lab.native_canvas("cockatoo"), clip=f"{R.SRC}/clip_cockatoo_5.mp4", unmarked=f"{R.SRC}/unmarked_cockatoo_5.mp4", arm=arm, cid=cid, key="exp033b-cockatoo-5", seed=int(rng.integers(0, 2**31))))
    R.lab.run_jobs(jobs, R.job, os.path.join(HERE, "results_clean_cockatoo.jsonl"), int(os.environ.get("W", "2")), header=R.lab.env_header({"exp": "EXP-033b", "jobs": len(jobs)}), label="geo33b", mem_gb=5)
