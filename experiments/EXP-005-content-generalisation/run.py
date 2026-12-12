#!/usr/bin/env python3
"""EXP-005 runner. usage: python3 run.py --src <user video> (single pre-registered run)"""
import argparse, json, os, platform, shutil, subprocess, sys, time
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, video_io, transforms, metrics
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.pipeline import decode_file
CFG = json.load(open(os.path.join(HERE, "config.json"))); B = CFG["ss_base"]
FF = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]
ENC = ["-t", "3", "-r", "30", "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p", "-an"]
SRC_CMD = {
    "real_dark": lambda s: ["-ss", "31", "-i", s, "-vf", "scale=1280:720"],
    "real_bright": lambda s: ["-ss", "31", "-i", s, "-vf", "scale=1280:720,eq=brightness=0.35:contrast=0.8"],
    "real_inverted": lambda s: ["-ss", "31", "-i", s, "-vf", "scale=1280:720,negate"],
    "mandelbrot": lambda s: ["-f", "lavfi", "-i", "mandelbrot=size=1280x720:rate=30"],
    "testsrc2": lambda s: ["-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30"],
    "gradients": lambda s: ["-f", "lavfi", "-i", "gradients=size=1280x720:rate=30:seed=7"],
    "cellauto": lambda s: ["-f", "lavfi", "-i", "cellauto=size=1280x720:rate=30:rule=110:random_seed=7:scroll=1"],
    "real_portrait": lambda s: ["-ss", "31", "-i", s, "-vf", "crop=405:720:(iw-405)/2:0,scale=1080:1920:flags=bicubic"],
}


def P(alpha, key, canvas):
    return Params(method="ss", strength=float(alpha), key=key, width=canvas[0], height=canvas[1], n_pos=B["n_pos"], masking=B["masking"], temporal=B["temporal"], fec=B["fec"], mask_floor=B["mask_floor"])


def tlist(c): return CFG["transforms_portrait"] if c == "real_portrait" else CFG["transforms_landscape"]


def job(a):
    c, trial, al = a["content"], a["trial"], a["alpha"]; canvas = tuple(CFG["contents"][c]["canvas"])
    work = os.path.join(a["work"], f"{c}_{trial}_{al}"); os.makedirs(work, exist_ok=True)
    bits = payload.pack(a["content_id"]); p = P(al, a["key"], canvas)
    frames = list(video_io.read_frames(a["srcfile"]))
    marked = os.path.join(work, "m.mp4")
    video_io.write_video(iter([(embed_frame(y, bits, p, i), u, v) for i, (y, u, v) in enumerate(frames)]), marked, canvas[0], canvas[1], 30.0, crf=18, preset="medium")
    base = dict(content=c, trial=trial, alpha=al, key=a["key"], content_id=a["content_id"])
    q = metrics.compare(a["unmarked"], marked)
    rows = [{**base, "kind": "quality", "psnr_y_export": q["psnr_y"], "ssim_y_export": q["ssim_y"], "size_ratio": os.path.getsize(marked) / os.path.getsize(a["unmarked"])}]
    for tn in tlist(c):
        tf = os.path.join(work, tn + ".mp4"); transforms.apply(transforms.CATALOG[tn], marked, tf)
        specs = [("key", p, "none"), ("wrong", P(al, a["wrong"], canvas), "none")]
        for lab, r in decode_file(tf, specs, canvas, bits).items():
            rows.append({**base, "kind": "marked" if lab == "key" else "sham_wrong_key", "transform": tn, **r})
        os.remove(tf)
    shutil.rmtree(work, ignore_errors=True); return rows


def control_job(a):
    c, tn = a["content"], a["transform"]; canvas = tuple(CFG["contents"][c]["canvas"]); work = os.path.join(a["work"], f"ctl_{c}_{tn}"); os.makedirs(work, exist_ok=True)
    tf = os.path.join(work, "t.mp4"); transforms.apply(transforms.CATALOG[tn], a["unmarked"], tf)
    specs = [(k, P(8, k, canvas), "none") for k in a["keys"]]
    rows = [{"kind": "control_unmarked", "content": c, "transform": tn, "key": k, **r} for k, r in decode_file(tf, specs, canvas, None).items()]
    shutil.rmtree(work, ignore_errors=True); return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--src", required=True); ap.add_argument("--work", default="/tmp/exp005"); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(); os.makedirs(a.work, exist_ok=True); srcfile, unmarked = {}, {}
    for c, build in SRC_CMD.items():
        srcfile[c] = os.path.join(a.work, f"src_{c}.mp4"); subprocess.run(FF + build(a.src) + ENC + [srcfile[c]], check=True)
        canvas = CFG["contents"][c]["canvas"]; unmarked[c] = os.path.join(a.work, f"unmarked_{c}.mp4")
        video_io.write_video(video_io.read_frames(srcfile[c]), unmarked[c], canvas[0], canvas[1], 30.0, crf=18, preset="medium")
    n = CFG["trials_per_content"]; rng = np.random.default_rng(CFG["seed"]); jobs = []
    for c in CFG["contents"]:
        for t in range(n):
            cid = int(rng.integers(0, 1 << 28))
            for al in CFG["alphas"]:
                jobs.append(dict(content=c, trial=t, alpha=al, key=f"{CFG['key_prefix']}-{c}-{t}", wrong=f"{CFG['key_prefix']}-{c}-{(t + 1) % n}x", content_id=cid, srcfile=srcfile[c], unmarked=unmarked[c], work=a.work))
    jobs.sort(key=lambda j: j["content"] != "real_portrait")        # heavy portrait jobs first
    cj = [dict(content=c, transform=tn, keys=[f"{CFG['key_prefix']}-ctl-{i}" for i in range(2)], unmarked=unmarked[c], work=a.work) for c in CFG["contents"] for tn in tlist(c)]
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
