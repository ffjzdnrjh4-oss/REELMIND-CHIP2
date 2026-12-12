#!/usr/bin/env python3
"""EXP-008 runner. usage: python3 run.py --src <user video> (single pre-registered run). Writes results.json."""
import argparse, json, os, shutil, subprocess, sys
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import video_io, transforms, signature as S, payload
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
CFG = json.load(open(os.path.join(HERE, "config.json"))); W, H = 1280, 720
FF = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]


def vsig(path):
    return S.video_signature((y for y, _, _ in video_io.read_frames(path, scale_to=(W, H))), video_io.probe(path)["fps"], CFG["visual"]["sample_every_s"])


def seg_job(a):
    i, start, src, work = a["i"], a["start"], a["src"], a["work"]; d = os.path.join(work, f"s{i}"); os.makedirs(d, exist_ok=True)
    ref = os.path.join(d, "ref.mp4")
    video_io.write_video(video_io.read_frames(src, start, 3.0), ref, W, H, 30.0, crf=18, preset="medium")
    out = {"i": i, "ref": vsig(ref).tolist(), "vt": {}, "at": {}}
    for tn in CFG["visual_transforms"]:
        tf = os.path.join(d, tn + ".mp4"); transforms.apply(transforms.CATALOG[tn], ref, tf); out["vt"][tn] = vsig(tf).tolist(); os.remove(tf)
    # marker interaction
    p = Params(method="ss", strength=8.0, key=f"d8-{i}", width=W, height=H, n_pos=10, masking=True, temporal="static", fec=True, mask_floor=0.05)
    bits = payload.pack(1000 + i); mk = os.path.join(d, "marked.mp4")
    video_io.write_video(iter([(embed_frame(y, bits, p, k), u, v) for k, (y, u, v) in enumerate(video_io.read_frames(src, start, 3.0))]), mk, W, H, 30.0, crf=18, preset="medium")
    out["marked"] = vsig(mk).tolist()
    # audio
    out["aref"] = S.audio_fingerprint(S.audio_pcm(src, start, 3.0)).tolist()
    for t in CFG["audio_transforms"]:
        af = os.path.join(d, t["name"] + ".m4a")
        subprocess.run(FF + ["-ss", str(start), "-t", "3.0", "-i", src, "-vn"] + t["args"] + [af], check=True)
        out["at"][t["name"]] = S.audio_fingerprint(S.audio_pcm(af)).tolist()
    shutil.rmtree(d, ignore_errors=True); return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--src", required=True); ap.add_argument("--work", default="/tmp/exp008"); a = ap.parse_args(); os.makedirs(a.work, exist_ok=True)
    jobs = [dict(i=i, start=3.0 * i, src=a.src, work=a.work) for i in range(12)]
    with Pool(4) as pool: res = sorted(pool.map(seg_job, jobs), key=lambda r: r["i"])
    json.dump({"src_sha256": video_io.sha256_file(a.src), "segments": res}, open(os.path.join(HERE, "results.json"), "w"))
    print("done")


if __name__ == "__main__":
    main()
