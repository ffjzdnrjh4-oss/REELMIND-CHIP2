#!/usr/bin/env python3
"""EXP-004 runner. usage: python3 run.py --src <video>   (single pre-registered run)"""
import argparse, importlib.util, json, os, platform, shutil, subprocess, sys, time
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, video_io, transforms, metrics
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
spec = importlib.util.spec_from_file_location("exp003run", os.path.join(ROOT, "experiments", "EXP-003-fec-weighting", "run.py"))
E3 = importlib.util.module_from_spec(spec); sys.modules["exp003run"] = E3; spec.loader.exec_module(E3)
CFG = json.load(open(os.path.join(HERE, "config.json"))); W, H = CFG["canvas"]; B = CFG["ss_base"]


def P(alpha, key, floor):
    return Params(method="ss", strength=float(alpha), key=key, width=W, height=H, n_pos=B["n_pos"], masking=B["masking"], temporal=B["temporal"], fec=B["fec"], mask_floor=float(floor))


def job(a):
    seg, trial, cond = a["seg"], a["trial"], a["cond"]; fl, al = cond["floor"], cond["alpha"]
    work = os.path.join(a["work"], f"{seg}_{trial}_{fl}_{al}"); os.makedirs(work, exist_ok=True)
    bits = payload.pack(a["content_id"]); s = CFG["segments"][seg]; p = P(al, a["key"], fl)
    frames = list(video_io.read_frames(a["src"], s["start"], s["duration"]))
    marked = os.path.join(work, "m.mp4")
    video_io.write_video(iter([(embed_frame(y, bits, p, i), u, v) for i, (y, u, v) in enumerate(frames)]), marked, W, H, a["fps"], crf=CFG["export"]["crf"], preset=CFG["export"]["preset"])
    base = dict(seg=seg, trial=trial, floor=fl, alpha=al, key=a["key"], content_id=a["content_id"])
    q = metrics.compare(a["unmarked"][seg], marked)
    rows = [{**base, "kind": "quality", "psnr_y_export": q["psnr_y"], "ssim_y_export": q["ssim_y"], "size_ratio": os.path.getsize(marked) / os.path.getsize(a["unmarked"][seg])}]
    for tn in CFG["transforms"]:
        tf = os.path.join(work, tn + ".mp4"); transforms.apply(transforms.CATALOG[tn], marked, tf)
        specs = [("key", p, "none"), ("wrong", P(al, a["wrong"], fl), "none")]
        for lab, r in E3.decode_all(tf, specs, bits).items():
            rows.append({**base, "kind": "marked" if lab == "key" else "sham_wrong_key", "transform": tn, **r})
        os.remove(tf)
    shutil.rmtree(work, ignore_errors=True); return rows


def control_job(a):
    seg, tn = a["seg"], a["transform"]; work = os.path.join(a["work"], f"ctl_{seg}_{tn}"); os.makedirs(work, exist_ok=True)
    tf = os.path.join(work, "t.mp4"); transforms.apply(transforms.CATALOG[tn], a["unmarked"][seg], tf)
    rows = [{"kind": "control_unmarked", "seg": seg, "transform": tn, "key": k, **r} for k in a["keys"] for r in [E3.decode_all(tf, [("c", P(8, k, 0.35), "none")], None)["c"]]]
    shutil.rmtree(work, ignore_errors=True); return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--src", required=True); ap.add_argument("--work", default="/tmp/exp004"); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(); os.makedirs(a.work, exist_ok=True); info = video_io.probe(a.src); fps = info["fps"]; unmarked = {}
    for seg, s in CFG["segments"].items():
        unmarked[seg] = os.path.join(a.work, f"unmarked_{seg}.mp4")
        video_io.write_video(video_io.read_frames(a.src, s["start"], s["duration"]), unmarked[seg], W, H, fps, crf=CFG["export"]["crf"], preset=CFG["export"]["preset"])
    n = CFG["trials_per_segment"]; rng = np.random.default_rng(CFG["seed"]); jobs = []
    for seg in CFG["segments"]:
        for t in range(n):
            cid = int(rng.integers(0, 1 << 28))
            for cond in CFG["conditions"]:
                jobs.append(dict(seg=seg, trial=t, cond=cond, key=f"{CFG['key_prefix']}-{seg}-{t}", wrong=f"{CFG['key_prefix']}-{seg}-{(t + 1) % n}x", content_id=cid, src=a.src, fps=fps, unmarked=unmarked, work=a.work))
    cj = [dict(seg=seg, transform=tn, keys=[f"{CFG['key_prefix']}-ctl-{i}" for i in range(4)], unmarked=unmarked, work=a.work) for seg in CFG["segments"] for tn in CFG["transforms"]]
    env = {"kind": "env", "ffmpeg": subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0], "python": platform.python_version(), "numpy": np.__version__, "src_sha256": video_io.sha256_file(a.src), "jobs": len(jobs)}
    t0 = time.time(); done = 0
    with open(os.path.join(HERE, "results.jsonl"), "w") as f, Pool(a.workers) as pool:
        f.write(json.dumps(env) + "\n")
        for rows in pool.imap_unordered(job, jobs):
            for r in rows: f.write(json.dumps(r) + "\n")
            f.flush(); done += 1
            if done % 8 == 0: print(f"[{time.time()-t0:6.0f}s] {done}/{len(jobs)}", flush=True)
        for rows in pool.imap_unordered(control_job, cj):
            for r in rows: f.write(json.dumps(r) + "\n")
    print(f"done {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
