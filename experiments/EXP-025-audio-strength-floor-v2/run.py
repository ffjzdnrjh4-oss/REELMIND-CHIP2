#!/usr/bin/env python3
"""EXP-025 runner. usage: python3 run.py --src <user video>"""
import argparse, json, os, platform, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import numpy as np
from reelmind_chip import audio_marker as am, payload, signature, video_io
CFG = json.load(open(os.path.join(HERE, "config.json"))); D = CFG["design"]; FS = 48000
FF = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]
ARGS = {"aac_128k": (["-c:a", "aac", "-b:a", "128k"], "m4a"), "aac_48k": (["-c:a", "aac", "-b:a", "48k"], "m4a"),
        "aac_24k_22k05": (["-c:a", "aac", "-b:a", "24k", "-ar", "22050"], "m4a"), "mp3_128k": (["-c:a", "libmp3lame", "-b:a", "128k"], "mp3"),
        "volume_0.5": (["-af", "volume=0.5", "-c:a", "aac", "-b:a", "96k"], "m4a"), "volume_2_clip": (["-af", "volume=2.0,alimiter=limit=1:level=disabled", "-c:a", "aac", "-b:a", "96k"], "m4a"),
        "resample_16k": (["-ar", "16000", "-c:a", "aac", "-b:a", "64k"], "m4a")}


def through(x, tn, work):
    if tn == "none": return x
    if tn == "trim_0.3s": return x[int(0.3 * FS):]
    args, ext = ARGS[tn]; out = os.path.join(work, f"t.{ext}")
    subprocess.run(FF + ["-f", "f32le", "-ar", str(FS), "-ac", "1", "-i", "-"] + args + [out], input=x.astype("<f4").tobytes(), check=True)
    y = signature.audio_pcm(out, sr=FS).astype(np.float32); os.remove(out); return y


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--src", required=True); ap.add_argument("--work", default="/tmp/exp025"); a = ap.parse_args(); os.makedirs(a.work, exist_ok=True)
    rng = np.random.default_rng(D["seed"]); rows = []
    for si, (st, du) in enumerate(D["segments_s"]):
        x = signature.audio_pcm(a.src, st, du, sr=FS).astype(np.float32)
        for tn in D["transforms"]:
            y = through(x, tn, a.work)
            for k in range(2):
                r = am.detect(y, FS, f"{D['key_prefix']}-ctl-{k}", D["marker"]["symbol_s"], expected_start=int(D["marker"]["start_s"] * FS))
                rows.append({"kind": "control_unmarked", "seg": si, "transform": tn, "detected": r["detected"], "mean_abs_z": round(r["mean_abs_z"], 3)})
        for t in range(D["keys_per_segment"]):
            key = f"{D['key_prefix']}-{si}-{t}"; cid = int(rng.integers(0, 1 << 28)); bits = payload.pack(cid)
            for sdb in D["strength_db"]:
                m = am.embed(x, FS, bits, key, sdb, D["marker"]["symbol_s"], int(D["marker"]["start_s"] * FS)); snr = am.snr_db(x, m)
                for tn in D["transforms"]:
                    y = through(m, tn, a.work)
                    r = am.detect(y, FS, key, D["marker"]["symbol_s"], expected_start=int(D["marker"]["start_s"] * FS))
                    w = am.detect(y, FS, key + "x", D["marker"]["symbol_s"], expected_start=int(D["marker"]["start_s"] * FS))
                    ex = bool(r["detected"] and r["content_id"] == cid)
                    rows.append({"kind": "marked", "seg": si, "trial": t, "strength_db": sdb, "transform": tn, "detected": r["detected"], "exact": ex, "snr_db": round(snr, 2), "mean_abs_z": round(r["mean_abs_z"], 3)})
                    rows.append({"kind": "sham_wrong_key", "seg": si, "trial": t, "strength_db": sdb, "transform": tn, "detected": w["detected"]})
        print("segment", si, "done", flush=True)
    with open(os.path.join(HERE, "results.jsonl"), "w") as f:
        f.write(json.dumps({"kind": "env", "ffmpeg": subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0], "python": platform.python_version(), "numpy": np.__version__, "src_sha256": video_io.sha256_file(a.src)}) + "\n")
        for r in rows: f.write(json.dumps(r) + "\n")
    print("done")


if __name__ == "__main__":
    main()
