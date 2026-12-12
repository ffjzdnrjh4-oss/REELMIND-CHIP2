#!/usr/bin/env python3
"""EXP-006 runner. usage: python3 run.py --src <user video>"""
import argparse, importlib.util, json, os, platform, shutil, subprocess, sys, time
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, video_io, transforms, metrics
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.pipeline import decode_file
spec = importlib.util.spec_from_file_location("exp005run", os.path.join(ROOT, "experiments", "EXP-005-content-generalisation", "run.py"))
E5 = importlib.util.module_from_spec(spec); sys.modules["exp005run"] = E5; spec.loader.exec_module(E5)
CFG = json.load(open(os.path.join(HERE, "config.json"))); B = CFG["ss_base"]; CANVAS = tuple(CFG["canvas"])


def P(key, floor):
    return Params(method="ss", strength=float(B["alpha"]), key=key, width=CANVAS[0], height=CANVAS[1], n_pos=B["n_pos"], masking=B["masking"], temporal=B["temporal"], fec=B["fec"], mask_floor=float(floor))


def job(a):
    c, trial, fl = a["content"], a["trial"], a["floor"]; work = os.path.join(a["work"], f"{c}_{trial}_{fl}"); os.makedirs(work, exist_ok=True)
    bits = payload.pack(a["content_id"]); p = P(a["key"], fl); frames = list(video_io.read_frames(a["srcfile"])); marked = os.path.join(work, "m.mp4")
    video_io.write_video(iter([(embed_frame(y, bits, p, i), u, v) for i, (y, u, v) in enumerate(frames)]), marked, CANVAS[0], CANVAS[1], 30.0, crf=18, preset="medium")
    base = dict(content=c, trial=trial, floor=fl, key=a["key"]); q = metrics.compare(a["unmarked"], marked)
    rows = [{**base, "kind": "quality", "psnr_y_export": q["psnr_y"], "ssim_y_export": q["ssim_y"], "size_ratio": os.path.getsize(marked) / os.path.getsize(a["unmarked"])}]
    for tn in CFG["transforms"]:
        tf = os.path.join(work, tn + ".mp4"); transforms.apply(transforms.CATALOG[tn], marked, tf)
        for lab, r in decode_file(tf, [("key", p, "none"), ("wrong", P(a["wrong"], fl), "none")], CANVAS, bits).items():
            rows.append({**base, "kind": "marked" if lab == "key" else "sham_wrong_key", "transform": tn, **r})
        os.remove(tf)
    shutil.rmtree(work, ignore_errors=True); return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--src", required=True); ap.add_argument("--work", default="/tmp/exp006"); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(); os.makedirs(a.work, exist_ok=True); srcfile, unmarked = {}, {}
    for c in CFG["contents_used"]:
        srcfile[c] = os.path.join(a.work, f"src_{c}.mp4"); subprocess.run(E5.FF + E5.SRC_CMD[c](a.src) + E5.ENC + [srcfile[c]], check=True)
        unmarked[c] = os.path.join(a.work, f"unmarked_{c}.mp4"); video_io.write_video(video_io.read_frames(srcfile[c]), unmarked[c], CANVAS[0], CANVAS[1], 30.0, crf=18, preset="medium")
    n = CFG["trials_per_content"]; rng = np.random.default_rng(CFG["seed"]); jobs = []
    for c in CFG["contents_used"]:
        for t in range(n):
            cid = int(rng.integers(0, 1 << 28))
            for fl in CFG["floors"]:
                jobs.append(dict(content=c, trial=t, floor=fl, key=f"{CFG['key_prefix']}-{c}-{t}", wrong=f"{CFG['key_prefix']}-{c}-{(t + 1) % n}x", content_id=cid, srcfile=srcfile[c], unmarked=unmarked[c], work=a.work))
    t0 = time.time(); done = 0
    with open(os.path.join(HERE, "results.jsonl"), "w") as f, Pool(a.workers) as pool:
        f.write(json.dumps({"kind": "env", "ffmpeg": subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0], "python": platform.python_version(), "numpy": np.__version__, "src_sha256": video_io.sha256_file(a.src), "jobs": len(jobs)}) + "\n")
        for rows in pool.imap_unordered(job, jobs):
            for r in rows: f.write(json.dumps(r) + "\n")
            f.flush(); done += 1
            if done % 6 == 0: print(f"[{time.time()-t0:6.0f}s] {done}/{len(jobs)}", flush=True)
    print(f"done {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
