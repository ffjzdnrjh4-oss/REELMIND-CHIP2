#!/usr/bin/env python3
"""EXP-012 runner. usage: python3 run.py --src <user video>"""
import argparse, importlib.util, json, os, platform, shutil, subprocess, sys, time
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, video_io, transforms, cli, metrics
from reelmind_chip.spec import Params
from reelmind_chip.detector import Detector
from reelmind_chip.pipeline import decode_aligned
spec = importlib.util.spec_from_file_location("exp005run", os.path.join(ROOT, "experiments", "EXP-005-content-generalisation", "run.py"))
E5 = importlib.util.module_from_spec(spec); sys.modules["exp005run"] = E5; spec.loader.exec_module(E5)
CFG = json.load(open(os.path.join(HERE, "config.json"))); W, H = CFG["canvas"]; M = CFG["marker"]; S = CFG["search"]; TT = CFG["translation_transforms"]


def P(key):
    return Params(method="ss", strength=float(M["alpha"]), key=key, width=W, height=H, n_pos=M["n_pos"], masking=M["masking"], temporal=M["temporal"], fec=M["fec"], mask_floor=float(M["floor"]))


def geo_vf(t):
    if t["kind"] == "crop":
        return f"crop=trunc((iw-{t['left']})/2)*2:trunc((ih-{t['top']})/2)*2:{t['left']}:{t['top']}:exact=1"
    return f"pad=iw+{t['left']}:ih+{t['top']}:{t['left']}:{t['top']}:black"


def geo(src, dst, t):
    transforms.apply(transforms.Transform("geo", "geometry+crf28", (("-vf", geo_vf(t)) + transforms.X264(28),)), src, dst)


def plain_decode(path, p, scale_to=None):
    d = Detector(p)
    for i, (y, _, _) in enumerate(video_io.read_frames(path, scale_to=scale_to)): d.update(y, i)
    return d.result()


def job(a):
    c, t, key = a["content"], a["trial"], a["key"]; work = os.path.join(a["work"], f"{c}_{t}"); os.makedirs(work, exist_ok=True)
    cid = int(a["cid"]); bits = payload.pack(cid); marked = os.path.join(work, "m.mp4"); cli.embed(a["src"], marked, key, cid, M["alpha"], M["floor"], crf=18)
    p, pw = P(key), P(a["wrong"]); base = dict(content=c, trial=t, key=key); rows = []
    for tn, tv in TT.items():
        tf = os.path.join(work, tn + ".mp4"); geo(marked, tf, tv)
        r = decode_aligned(tf, p, search_frames=S["search_frames"], max_shift=S["max_shift_blocks"], true_bits=bits)
        rows.append({**base, "kind": "marked_search", "transform": tn, **{k: (list(v) if isinstance(v, tuple) else v) for k, v in r.items()}})
        res = plain_decode(tf, p)                       # no search, no rescale
        rows.append({**base, "kind": "marked_nosearch", "transform": tn, "detected": res.detected, "exact": bool(res.detected and np.array_equal(res.bits, bits))})
        rw = decode_aligned(tf, pw, search_frames=S["search_frames"], max_shift=S["max_shift_blocks"])
        rows.append({**base, "kind": "sham_wrong_key", "transform": tn, "detected": rw["detected"], "mean_abs_z": rw["mean_abs_z"]})
        os.remove(tf)
    cf = os.path.join(work, "c28.mp4"); transforms.apply(transforms.CATALOG["x264_crf28"], marked, cf)
    for e in CFG["scale_mismatch"]["epsilons"]:
        w2, h2 = int(round(W * (1 + e) / 2)) * 2, int(round(H * (1 + e) / 2)) * 2
        res = plain_decode(cf, p, scale_to=(w2, h2))
        rows.append({**base, "kind": "scale_mismatch", "epsilon": e, "size": [w2, h2], "detected": res.detected, "exact": bool(res.detected and np.array_equal(res.bits, bits)), "mean_abs_z": round(res.mean_abs_z, 3)})
    shutil.rmtree(work, ignore_errors=True); return rows


def control_job(a):
    c = a["content"]; work = os.path.join(a["work"], f"ctl_{c}"); os.makedirs(work, exist_ok=True); unm = os.path.join(work, "u.mp4")
    video_io.write_video(video_io.read_frames(a["src"]), unm, W, H, 30.0, crf=18, preset="medium"); rows = []
    for tn in ("crop_13x2", "pad_5x3", "pad_20x11"):
        tf = os.path.join(work, tn + ".mp4"); geo(unm, tf, TT[tn])
        for k in a["keys"]:
            r = decode_aligned(tf, P(k), search_frames=S["search_frames"], max_shift=S["max_shift_blocks"])
            rows.append({"kind": "control_unmarked", "content": c, "transform": tn, "key": k, "detected": r["detected"], "mean_abs_z": r["mean_abs_z"]})
        os.remove(tf)
    shutil.rmtree(work, ignore_errors=True); return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--src", required=True); ap.add_argument("--work", default="/tmp/exp012"); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(); os.makedirs(a.work, exist_ok=True); srcs = {}
    for c in CFG["contents"]:
        srcs[c] = os.path.join(a.work, f"src_{c}.mp4")
        subprocess.run(E5.FF + E5.SRC_CMD[c](a.src) + ["-t", str(CFG["clip_s"])] + E5.ENC[2:] + [srcs[c]], check=True)
    n = CFG["trials_per_content"]; rng = np.random.default_rng(CFG["seed"]); jobs = []
    for c in CFG["contents"]:
        for t in range(n):
            jobs.append(dict(content=c, trial=t, key=f"{CFG['key_prefix']}-{c}-{t}", wrong=f"{CFG['key_prefix']}-{c}-{(t + 1) % n}x", cid=int(rng.integers(0, 1 << 28)), src=srcs[c], work=a.work))
    cj = [dict(content=c, keys=[f"{CFG['key_prefix']}-ctl-{i}" for i in range(2)], src=srcs[c], work=a.work) for c in CFG["contents"]]
    t0 = time.time(); done = 0
    with open(os.path.join(HERE, "results.jsonl"), "w") as f, Pool(a.workers) as pool:
        f.write(json.dumps({"kind": "env", "ffmpeg": subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0], "python": platform.python_version(), "numpy": np.__version__, "src_sha256": video_io.sha256_file(a.src), "jobs": len(jobs)}) + "\n")
        for rows in pool.imap_unordered(job, jobs):
            for r in rows: f.write(json.dumps(r) + "\n")
            f.flush(); done += 1; print(f"[{time.time()-t0:6.0f}s] {done}/{len(jobs)}", flush=True)
        for rows in pool.imap_unordered(control_job, cj):
            for r in rows: f.write(json.dumps(r) + "\n")
    print(f"done {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
