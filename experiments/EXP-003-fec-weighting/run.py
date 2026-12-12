#!/usr/bin/env python3
"""EXP-003 runner. usage: python3 run.py --src <video> [--workers 4]  (single pre-registered run)"""
import argparse, json, os, platform, shutil, subprocess, sys, time
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, video_io, transforms, metrics
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.detector import Detector
CFG = json.load(open(os.path.join(HERE, "config.json"))); W, H = CFG["canvas"]; SS = CFG["ss"]


def P(strength, key, fec):
    return Params(method="ss", strength=float(strength), key=key, width=W, height=H, n_pos=SS["n_pos"], masking=SS["masking"], temporal=SS["temporal"], fec=fec)


def decode_all(path, specs, true_bits):
    """specs: list of (label, Params, weighting). One pass over the file; DCT computed once per frame."""
    dets = {lab: Detector(p, weighting=w) for lab, p, w in specs}
    info = video_io.probe(path)
    scale = None if (info["width"], info["height"]) == (W, H) else (W, H)
    for i, (y, _, _) in enumerate(video_io.read_frames(path, scale_to=scale)):
        coefs = next(iter(dets.values())).coefs_for(y)
        for d in dets.values(): d.update_coefs(coefs, i)
    out = {}
    for lab, d in dets.items():
        r = d.result()
        row = {"detected": r.detected, "mean_abs_z": round(r.mean_abs_z, 3)}
        if true_bits is not None:
            row["ber"] = metrics.ber(r.bits, true_bits); row["exact"] = bool(r.detected and np.array_equal(r.bits, true_bits))
        out[lab] = row
    return out


def job(a):
    seg, trial, st = a["seg"], a["trial"], a["strength"]
    work = os.path.join(a["work"], f"{seg}_{trial}_{st}"); os.makedirs(work, exist_ok=True)
    key, wrong = a["key"], a["wrong"]; bits = payload.pack(a["content_id"])
    s = CFG["segments"][seg]; frames = list(video_io.read_frames(a["src"], s["start"], s["duration"]))
    rows = []
    for mode in CFG["modes"]:
        p = P(st, key, mode == "fec")
        out_frames = [(embed_frame(y, bits, p, i), u, v) for i, (y, u, v) in enumerate(frames)]
        marked = os.path.join(work, f"{mode}.mp4")
        video_io.write_video(iter(out_frames), marked, W, H, a["fps"], crf=CFG["export"]["crf"], preset=CFG["export"]["preset"])
        base = dict(seg=seg, trial=trial, strength=st, mode=mode, key=key, content_id=a["content_id"])
        q = metrics.compare(a["unmarked"][seg], marked)
        rows.append({**base, "kind": "quality", "psnr_y_export": q["psnr_y"], "ssim_y_export": q["ssim_y"],
                     "size_ratio": os.path.getsize(marked) / os.path.getsize(a["unmarked"][seg])})
        for tn in CFG["transforms"]:
            tf = os.path.join(work, f"{mode}_{tn}.mp4"); transforms.apply(transforms.CATALOG[tn], marked, tf)
            specs = [(f"{m}|{w}|{kk}", P(st, k, m == "fec"), w) for m in CFG["modes"] for w in CFG["weightings"] for kk, k in (("key", key), ("wrong", wrong))]
            for lab, r in decode_all(tf, specs, bits).items():
                dm, dw, kk = lab.split("|")
                rows.append({**base, "kind": "marked" if kk == "key" else "sham_wrong_key", "transform": tn, "decoder_mode": dm, "weighting": dw, **r})
            os.remove(tf)
    shutil.rmtree(work, ignore_errors=True)
    return rows


def control_job(a):
    seg, tn = a["seg"], a["transform"]; work = os.path.join(a["work"], f"ctl_{seg}_{tn}"); os.makedirs(work, exist_ok=True)
    tf = os.path.join(work, "t.mp4"); transforms.apply(transforms.CATALOG[tn], a["unmarked"][seg], tf)
    specs = [(f"{m}|{w}|{k}", P(5, k, m == "fec"), w) for m in CFG["modes"] for w in CFG["weightings"] for k in a["keys"]]
    rows = []
    for lab, r in decode_all(tf, specs, None).items():
        dm, dw, k = lab.split("|"); rows.append({"kind": "control_unmarked", "seg": seg, "transform": tn, "decoder_mode": dm, "weighting": dw, "key": k, **r})
    shutil.rmtree(work, ignore_errors=True); return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--src", required=True); ap.add_argument("--work", default="/tmp/exp003"); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(); os.makedirs(a.work, exist_ok=True)
    info = video_io.probe(a.src); fps = info["fps"]
    unmarked = {}
    for seg, s in CFG["segments"].items():
        unmarked[seg] = os.path.join(a.work, f"unmarked_{seg}.mp4")
        video_io.write_video(video_io.read_frames(a.src, s["start"], s["duration"]), unmarked[seg], W, H, fps, crf=CFG["export"]["crf"], preset=CFG["export"]["preset"])
    n = CFG["trials_per_segment"]; rng = np.random.default_rng(CFG["seed"]); jobs = []
    for seg in CFG["segments"]:
        for t in range(n):
            cid = int(rng.integers(0, 1 << 28))
            for st in SS["strengths"]:
                jobs.append(dict(seg=seg, trial=t, strength=st, key=f"{CFG['key_prefix']}-{seg}-{t}", wrong=f"{CFG['key_prefix']}-{seg}-{(t + 1) % n}x",
                                 content_id=cid, src=a.src, fps=fps, unmarked=unmarked, work=a.work))
    cj = [dict(seg=seg, transform=tn, keys=[f"{CFG['key_prefix']}-ctl-{i}" for i in range(4)], unmarked=unmarked, work=a.work) for seg in CFG["segments"] for tn in CFG["transforms"]]
    env = {"kind": "env", "ffmpeg": subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0], "python": platform.python_version(),
           "numpy": np.__version__, "src_sha256": video_io.sha256_file(a.src), "jobs": len(jobs)}
    t0 = time.time(); done = 0
    with open(os.path.join(HERE, "results.jsonl"), "w") as f, Pool(a.workers) as pool:
        f.write(json.dumps(env) + "\n")
        for rows in pool.imap_unordered(job, jobs):
            for r in rows: f.write(json.dumps(r) + "\n")
            f.flush(); done += 1; print(f"[{time.time()-t0:6.0f}s] {done}/{len(jobs)}", flush=True)
        for rows in pool.imap_unordered(control_job, cj):
            for r in rows: f.write(json.dumps(r) + "\n")
    print(f"done {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
