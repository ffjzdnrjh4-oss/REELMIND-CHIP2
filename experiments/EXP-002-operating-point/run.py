#!/usr/bin/env python3
"""EXP-002 runner. usage: python3 run.py dev|test|quality --src <video> [--workers 4]
Reuses the EXP-001 job functions (encode/transform/decode) with EXP-002's pre-registered config."""
import argparse, importlib.util, json, os, platform, subprocess, sys, time
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import video_io

spec = importlib.util.spec_from_file_location("exp001run", os.path.join(ROOT, "experiments", "EXP-001-marker-ss-vs-qim", "run.py"))
E1 = importlib.util.module_from_spec(spec); sys.modules["exp001run"] = E1; spec.loader.exec_module(E1)
CFG = json.load(open(os.path.join(HERE, "config.json")))
E1.CFG = CFG                       # job functions read the module-level CFG
W, H = CFG["canvas"]


def quality_job(a):
    """Pre-codec visibility proxies for one (method, strength, segment), first 30 frames."""
    from reelmind_chip import payload
    from reelmind_chip.embedder import embed_frame
    p = E1.params(a["method"], a["strength"], a["key"]); bits = payload.pack(a["content_id"])
    s = CFG["segments"][a["seg"]]
    frames = []
    for i, (y, _, _) in enumerate(video_io.read_frames(a["src"], s["start"], 1.0)):
        if i >= 30: break
        frames.append(y)
    psnr, md, flat_md, frac3, p999, per = [], [], [], [], [], []
    for i, y in enumerate(frames):
        ym = embed_frame(y, bits, p, i)
        d = np.abs(ym.astype(np.int16) - y.astype(np.int16)).astype(np.float32)
        blk = y.astype(np.float32).reshape(H // 8, 8, W // 8, 8).transpose(0, 2, 1, 3).reshape(H // 8, W // 8, 64)
        flat = (blk.std(axis=2) < CFG["quality_proxies"]["flat_block_std"])
        db = d.reshape(H // 8, 8, W // 8, 8).transpose(0, 2, 1, 3).reshape(H // 8, W // 8, 64).mean(axis=2)
        mse = float(np.mean(d ** 2)); psnr.append(float("inf") if mse == 0 else 10 * np.log10(255 ** 2 / mse))
        per.append(float(d.mean())); flat_md.append(float(db[flat].mean()) if flat.any() else float("nan"))
        frac3.append(float((d >= 3).mean())); p999.append(float(np.percentile(d, 99.9)))
    return dict(phase="quality", kind="visibility", method=a["method"], strength=a["strength"], segment=a["seg"],
                psnr_y=float(np.mean(psnr)), mean_abs_d=float(np.mean(per)), flat_block_mean_abs_d=float(np.nanmean(flat_md)),
                frac_pix_ge3=float(np.mean(frac3)), p999_abs_d=float(np.mean(p999)), flicker_std=float(np.std(per)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["dev", "test", "quality"]); ap.add_argument("--src", required=True)
    ap.add_argument("--work", default="/tmp/exp002"); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(); os.makedirs(a.work, exist_ok=True)
    info = video_io.probe(a.src)
    ops = [(m, st) for m, c in CFG["methods"].items() for st in c["dev_grid_strength"]]
    out = os.path.join(HERE, f"results-{a.phase}.jsonl")
    if a.phase == "quality":
        segs = ["dev"] + CFG["test"]["segments"]
        jobs = [dict(method=m, strength=st, seg=s, key="d2q", content_id=123456, src=a.src) for (m, st) in ops for s in segs]
        with open(out, "w") as f, Pool(a.workers) as pool:
            for r in pool.imap_unordered(quality_job, jobs): f.write(json.dumps(r) + "\n")
        print("quality rows", len(jobs)); return
    env = {"ffmpeg": subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0], "python": platform.python_version(),
           "numpy": np.__version__, "cpus": os.cpu_count(), "src_sha256": video_io.sha256_file(a.src),
           "src_info": {k: info[k] for k in ("width", "height", "fps", "codec", "duration")}}
    segs = ["dev"] if a.phase == "dev" else CFG["test"]["segments"]
    unmarked = {}
    for seg in segs:
        unmarked[seg] = os.path.join(a.work, f"unmarked_{seg}.mp4"); E1.export_unmarked(a.src, seg, unmarked[seg])
    cp = CFG["dev"] if a.phase == "dev" else CFG["test"]
    n = cp["trials"] if a.phase == "dev" else cp["trials_per_segment"]
    rng = np.random.default_rng(cp["seed"])
    keys = {s: [f"{cp['key_prefix']}-{s}-{i}" for i in range(n)] for s in segs}
    ids = {s: [int(x) for x in rng.integers(0, 1 << 28, n)] for s in segs}
    sham = a.phase == "test"
    jobs = [dict(phase=a.phase, seg=s, method=m, strength=st, trial=i, key=keys[s][i], other_key=keys[s][(i + 1) % n], content_id=ids[s][i],
                 src=a.src, fps=info["fps"], unmarked=unmarked, transforms=CFG["transforms"], sham=sham, work=a.work)
            for s in segs for (m, st) in ops for i in range(n)]
    cjobs = []
    if sham:
        ck = keys[segs[0]][: CFG["test"]["controls_keys"]]
        cjobs = [dict(phase=a.phase, seg=s, transform=t, ops=ops, keys=ck, unmarked=unmarked, work=a.work) for s in segs for t in CFG["transforms"]]
    t0 = time.time(); done = 0
    with open(out, "w") as f, Pool(a.workers) as pool:
        f.write(json.dumps({"kind": "env", **env, "phase": a.phase, "ops": ops, "n_trials": n}) + "\n")
        for rows in pool.imap_unordered(E1.marked_job, jobs):
            for r in rows: f.write(json.dumps(r) + "\n")
            f.flush(); done += 1
            if done % 10 == 0: print(f"[{time.time()-t0:6.0f}s] {done}/{len(jobs)}", flush=True)
        for rows in pool.imap_unordered(E1.control_job, cjobs):
            for r in rows: f.write(json.dumps(r) + "\n")
    print(f"done {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
