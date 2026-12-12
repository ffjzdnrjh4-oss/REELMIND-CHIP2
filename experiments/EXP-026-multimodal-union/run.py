#!/usr/bin/env python3
"""EXP-026 runner. usage: python3 run.py --src <user video>"""
import argparse, json, os, platform, shutil, subprocess, sys, time
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, video_io, transforms, cli
from reelmind_chip.pipeline import decode_file
CFG = json.load(open(os.path.join(HERE, "config.json"))); D = CFG["design"]; CANVAS = tuple(D["canvas"]); VM = D["video_marker"]
FF = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]


def deliver(marked, scen, dst, repl):
    vstep = [x for x in transforms.CATALOG[scen["video"]].args[0] if x != "-an"]
    if scen["audio"] == "replaced":
        cmd = FF + ["-i", marked, "-i", repl, "-map", "0:v", "-map", "1:a"] + vstep + ["-c:a", "aac", "-b:a", "64k", "-shortest", dst]
    else:
        cmd = FF + ["-i", marked] + vstep + ["-c:a", "aac", "-b:a", "64k", dst]
    subprocess.run(cmd, check=True)


def prm(key):
    return cli._params({"width": CANVAS[0], "height": CANVAS[1]}, key, VM["alpha"], VM["floor"], VM["n_pos"])


def job(a):
    c, t, key = a["content"], a["trial"], a["key"]; work = os.path.join(a["work"], f"{c}_{t}"); os.makedirs(work, exist_ok=True)
    cid = int(a["cid"]); bits = payload.pack(cid); marked = os.path.join(work, "m.mp4")
    cli.embed(a["src"], marked, key, cid, VM["alpha"], VM["floor"], n_pos=VM["n_pos"], audio_db=D["audio_marker_db"])
    rows = []; base = dict(content=c, trial=t)
    for sn, sc in D["scenarios"].items():
        tf = os.path.join(work, sn + ".mp4"); deliver(marked, sc, tf, a["repl"])
        v = decode_file(tf, [("k", prm(key), "none"), ("w", prm(a["wrong"]), "none")], CANVAS, bits)
        au = cli.detect_audio(tf, key); aw = cli.detect_audio(tf, a["wrong"])
        rows.append({**base, "kind": "scenario", "scenario": sn, "video_exact": v["k"]["exact"], "video_detected": v["k"]["detected"], "audio_exact": bool(au["detected"] and au.get("content_id") == cid),
                     "audio_detected": au["detected"], "audio_id": au.get("content_id"), "cid": cid, "video_wrong_detected": v["w"]["detected"], "audio_wrong_detected": aw["detected"]})
        os.remove(tf)
    shutil.rmtree(work, ignore_errors=True); return rows


def control_job(a):
    work = os.path.join(a["work"], f"ctl_{a['content']}"); os.makedirs(work, exist_ok=True); unm = os.path.join(work, "u.mp4")
    video_io.write_video(video_io.read_frames(a["src"]), unm, CANVAS[0], CANVAS[1], 30.0, crf=18, audio_src=a["src"]); tf = os.path.join(work, "t.mp4")
    deliver(unm, D["scenarios"]["S1_abr540_400k_aac64"], tf, a["repl"]); rows = []
    for k in a["keys"]:
        v = decode_file(tf, [("k", prm(k), "none")], CANVAS, None)["k"]; au = cli.detect_audio(tf, k)
        rows.append({"kind": "control_unmarked", "content": a["content"], "key": k, "video_detected": v["detected"], "audio_detected": au["detected"]})
    shutil.rmtree(work, ignore_errors=True); return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--src", required=True); ap.add_argument("--work", default="/tmp/exp026"); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(); os.makedirs(a.work, exist_ok=True); srcs = {}
    repl = os.path.join(a.work, "replacement.m4a")
    subprocess.run(FF + ["-f", "lavfi", "-i", "anoisesrc=color=pink:amplitude=0.2:sample_rate=48000", "-t", str(D["clip_s"]), "-c:a", "aac", "-b:a", "64k", repl], check=True)
    for c, d in D["contents"].items():
        srcs[c] = os.path.join(a.work, f"src_{c}.mp4")
        subprocess.run(FF + ["-ss", str(d["ss"]), "-i", a.src, "-t", str(D["clip_s"]), "-vf", "crop=405:720:(iw-405)/2:0,scale=1080:1920:flags=bicubic", "-r", "30", "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", srcs[c]], check=True)
    n = D["trials_per_content"]; rng = np.random.default_rng(D["seed"]); jobs = []
    for c in D["contents"]:
        for t in range(n):
            jobs.append(dict(content=c, trial=t, key=f"{D['key_prefix']}-{c}-{t}", wrong=f"{D['key_prefix']}-{c}-{(t + 1) % n}x", cid=int(rng.integers(0, 1 << 28)), src=srcs[c], work=a.work, repl=repl))
    cj = [dict(content=c, keys=[f"{D['key_prefix']}-ctl-{i}" for i in range(2)], src=srcs[c], work=a.work, repl=repl) for c in D["contents"]]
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
