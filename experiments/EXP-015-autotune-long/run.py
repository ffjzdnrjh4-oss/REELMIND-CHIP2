#!/usr/bin/env python3
"""EXP-015 runner. usage: python3 run.py --src <user video>"""
import argparse, importlib.util, json, os, platform, shutil, subprocess, sys, time
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, video_io, transforms, metrics, cli, tune
from reelmind_chip.pipeline import decode_file
spec = importlib.util.spec_from_file_location("exp005run", os.path.join(ROOT, "experiments", "EXP-005-content-generalisation", "run.py"))
E5 = importlib.util.module_from_spec(spec); sys.modules["exp005run"] = E5; spec.loader.exec_module(E5)
CFG = json.load(open(os.path.join(HERE, "config.json"))); D = CFG["design"]; CANVAS = tuple(D["canvas"]); CLIP = D["clip_s"]
LADDER = tuple((float(a), float(f)) for a, f in D["ladder"]); FIXED = (float(D["arms"]["fixed"][0]), float(D["arms"]["fixed"][1]))


def prm(key, a, f):
    return cli._params({"width": CANVAS[0], "height": CANVAS[1]}, key, a, f)


def job(a):
    c, t, key = a["content"], a["trial"], a["key"]; work = os.path.join(a["work"], f"{c}_{t}"); os.makedirs(work, exist_ok=True)
    base = dict(content=c, trial=t, key=key)
    tr = tune.autotune(a["src_pre"], key, 0.0, float(CLIP), LADDER, tuple(D["preflight_profiles"]), margin=D["margin"])
    rows = [{**base, "kind": "autotune", "status": tr["status"], "first_pass": tr["first_pass"], "chosen": tr["chosen"], "rungs_tried": len(tr["trace"]),
             "trace": [{"alpha": x["alpha"], "floor": x["floor"], "all_exact": x["all_exact"]} for x in tr["trace"]]}]
    arms = {"fixed": FIXED}
    if tr["status"] == "ok":
        arms["autotune"] = (tr["chosen"]["alpha"], tr["chosen"]["floor"])
    unm = os.path.join(work, "unmarked.mp4")
    video_io.write_video(video_io.read_frames(a["src"]), unm, CANVAS[0], CANVAS[1], 30.0, crf=18, preset="medium")
    cid = int(a["cid"]); bits = payload.pack(cid); cache = {}
    for arm, (al, fl) in arms.items():
        if (al, fl) in cache:                      # identical setting already measured -> reuse the same rows
            for r in cache[(al, fl)]: rows.append({**r, "arm": arm})
            continue
        marked = os.path.join(work, f"m_{al}_{fl}.mp4"); cli.embed(a["src"], marked, key, cid, al, fl, crf=18)
        q = metrics.compare(unm, marked); out = [{**base, "kind": "quality", "alpha": al, "floor": fl, "psnr_y": q["psnr_y"], "ssim_y": q["ssim_y"], "size_ratio": os.path.getsize(marked) / os.path.getsize(unm)}]
        p, pw = prm(key, al, fl), prm(a["wrong"], al, fl)
        for tn in D["heldout_transforms"]:
            tf = os.path.join(work, tn + ".mp4"); transforms.apply(transforms.CATALOG[tn], marked, tf)
            for lab, r in decode_file(tf, [("key", p, "none"), ("wrong", pw, "none")], CANVAS, bits).items():
                out.append({**base, "kind": "marked" if lab == "key" else "sham_wrong_key", "alpha": al, "floor": fl, "transform": tn, **r})
            os.remove(tf)
        os.remove(marked); cache[(al, fl)] = out
        for r in out: rows.append({**r, "arm": arm})
    shutil.rmtree(work, ignore_errors=True); return rows


def control_job(a):
    c = a["content"]; work = os.path.join(a["work"], f"ctl_{c}"); os.makedirs(work, exist_ok=True); unm = os.path.join(work, "u.mp4")
    video_io.write_video(video_io.read_frames(a["src"]), unm, CANVAS[0], CANVAS[1], 30.0, crf=18, preset="medium"); rows = []
    for tn in D["heldout_transforms"]:
        tf = os.path.join(work, tn + ".mp4"); transforms.apply(transforms.CATALOG[tn], unm, tf)
        for k, r in decode_file(tf, [(k, prm(k, *FIXED), "none") for k in a["keys"]], CANVAS, None).items():
            rows.append({"kind": "control_unmarked", "content": c, "transform": tn, "key": k, **r})
        os.remove(tf)
    shutil.rmtree(work, ignore_errors=True); return rows


def build(c, seg, src):
    t = ["-t", str(CLIP)]
    if c in ("real_portrait", "real_portrait_inv"):
        vf = "crop=405:720:(iw-405)/2:0,scale=720:1280:flags=bicubic" + (",negate" if c == "real_portrait_inv" else "")
        return ["-ss", "2" if seg == "pre" else "24", "-i", src, "-vf", vf] + t
    if c == "testsrc2":
        return ["-f", "lavfi", "-i", "testsrc2=size=720x1280:rate=30"] + (["-ss", "12"] if seg == "held" else []) + t
    return ["-f", "lavfi", "-i", f"gradients=size=720x1280:rate=30:seed={7 if seg == 'pre' else 8}"] + t


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--src", required=True); ap.add_argument("--work", default="/tmp/exp015"); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(); os.makedirs(a.work, exist_ok=True); pre, held = {}, {}
    enc = ["-r", "30", "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p", "-an"]
    for c in D["contents"]:
        for seg, dct in (("pre", pre), ("held", held)):
            dct[c] = os.path.join(a.work, f"src_{c}_{seg}.mp4"); subprocess.run(E5.FF + build(c, seg, a.src) + enc + [dct[c]], check=True)
    n = D["trials_per_content"]; rng = np.random.default_rng(D["seed"]); jobs = []
    for c in D["contents"]:
        for t in range(n):
            jobs.append(dict(content=c, trial=t, key=f"{D['key_prefix']}-{c}-{t}", wrong=f"{D['key_prefix']}-{c}-{(t + 1) % n}x", cid=int(rng.integers(0, 1 << 28)), src_pre=pre[c], src=held[c], work=a.work))
    cj = [dict(content=c, keys=[f"{D['key_prefix']}-ctl-{i}" for i in range(2)], src=held[c], work=a.work) for c in D["contents"]]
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
