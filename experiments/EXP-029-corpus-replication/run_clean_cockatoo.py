#!/usr/bin/env python3
"""EXP-029b: clean re-run of the EXP-029 design on the two cockatoo excerpts (start 5 s and 10 s) that were corrupted by input-side seeking in the
original run (experiments/ERRATA-cockatoo-seek.md). Same code, conditions, transforms and controls; new content ids and keys (prefix exp029b).
Rows go to results_clean_cockatoo.jsonl; analyze_clean.py pools them with the unaffected rows of the original run."""
import importlib.util, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import numpy as np
from reelmind_chip import lab, video_io
spec = importlib.util.spec_from_file_location("e29", os.path.join(HERE, "run.py")); R = importlib.util.module_from_spec(spec); sys.modules["e29"] = R; spec.loader.exec_module(R)   # registered so that multiprocessing can pickle R.job by reference
CFG = R.CFG
if __name__ == "__main__":
    work = "/tmp/exp029"; rng = np.random.default_rng(20292); jobs, cjobs = [], []
    canvas = lab.native_canvas("cockatoo")
    for st in (5, 10):
        clip = os.path.join(work, f"clip_cockatoo_{st}.mp4"); lab.make_clip("cockatoo", st, CFG["clip_s"], clip, canvas)
        unmarked = os.path.join(work, f"unmarked_cockatoo_{st}.mp4")
        video_io.write_video(video_io.read_frames(clip), unmarked, canvas[0], canvas[1], video_io.probe(clip)["fps"], crf=CFG["export_crf"])
        cid = int(rng.integers(0, 1 << 28))
        for cond in CFG["conditions"]:
            jobs.append(dict(src="cockatoo", start=st, canvas=canvas, clip=clip, unmarked=unmarked, cond=cond, cid=cid, key=f"exp029b-cockatoo-{st}", wrong=f"exp029b-cockatoo-{st}-wrong", work=work))
        for tn in CFG["transforms"]:
            cjobs.append(dict(src="cockatoo", start=st, canvas=canvas, unmarked=unmarked, transform=tn, keys=[f"exp029b-ctl-{i}" for i in range(2)], work=work))
    out = os.path.join(HERE, "results_clean_cockatoo.jsonl")
    lab.run_jobs(jobs, R.job, out, int(os.environ.get("W", "2")), header=lab.env_header({"exp": "EXP-029b", "jobs": len(jobs)}), label="mark29b")
    with open(out, "a") as f, __import__("multiprocessing").Pool(int(os.environ.get("W", "2"))) as pool:
        for r in pool.imap_unordered(R.control_job, cjobs):
            for row in r: f.write(json.dumps(row) + "\n")
    print("done")
