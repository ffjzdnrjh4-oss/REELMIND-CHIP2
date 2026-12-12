#!/usr/bin/env python3
"""Build a participant-facing kit. usage: python3 make_kit.py --out /tmp/human_kit [--seed 7] [--video-only]
Uses the lab corpus (REELMIND_CORPUS_DIR) and the levels below. Participants get index.html (+ audio.html) and the media; key.json is the
experimenter's secret. Nothing here is published anywhere; the output directory is local."""
import argparse, json, os, random, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import numpy as np
from reelmind_chip import payload, lab, video_io, geometry as G
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame

CONTENTS = [("user", 12.0), ("cockatoo", 5.0), ("bbb", 0.2), ("bikes", 3.5)]
LEVELS = {"std_a3": {"alpha": 3.0}, "std_a4.5": {"alpha": 4.5}, "std_a6": {"alpha": 6.0}, "std_a8": {"alpha": 8.0}, "a4.5_pilot1.0": {"alpha": 4.5, "pilot": 1.0}}
AUDIO_LEVELS_DB = [-32.0, -26.0, -20.0]


def build_video(out, rng):
    os.makedirs(os.path.join(out, "media"), exist_ok=True); trials, key = [], []
    for ci, (src, st) in enumerate(CONTENTS):
        canvas = lab.native_canvas(src); W, H = canvas
        clip = os.path.join(out, f"_clip_{src}.mp4"); lab.make_clip(src, st, 3.0, clip, canvas)
        fps = video_io.probe(clip)["fps"]; unmarked = os.path.join(out, "media", f"{src}_orig.mp4")
        video_io.write_video(video_io.read_frames(clip), unmarked, W, H, fps, crf=18)
        bits = payload.pack(int(rng.integers(0, 1 << 28)))
        for lvl, cfg in LEVELS.items():
            p = Params(key=f"kit-{src}", width=W, height=H, strength=cfg["alpha"], n_pos=10, masking=True, mask_floor=0.05, fec=True)
            def emb(y, i, p=p, cfg=cfg):
                o = embed_frame(y, bits, p, i)
                if cfg.get("pilot"):
                    o = np.clip(np.rint(G.embed_pilots(o.astype(np.float32), y, p.key, cfg["pilot"], 12)), 0, 255).astype(np.uint8)
                return o
            m = os.path.join(out, "media", f"{src}_{lvl}.mp4"); lab.mark_clip(clip, m, emb, W, H, crf=18, fps=fps)
            side = rng.choice(["left", "right"]); tid = f"v{ci}_{lvl}"
            L, R = (m, unmarked) if side == "left" else (unmarked, m)
            trials.append({"id": tid, "kind": "video2afc", "left": "media/" + os.path.basename(L), "right": "media/" + os.path.basename(R)})
            key.append({"id": tid, "kind": "video2afc", "level": lvl, "content": src, "marked_side": str(side)})
        os.remove(clip)
        tid = f"c{ci}"; trials.append({"id": tid, "kind": "video2afc", "left": "media/" + os.path.basename(unmarked), "right": "media/" + os.path.basename(unmarked)}); key.append({"id": tid, "kind": "catch"})
    order = list(range(len(trials))); rng.shuffle(order)
    return [trials[i] for i in order], key


def build_audio(out, rng):
    from reelmind_chip import audio_marker as AM
    os.makedirs(os.path.join(out, "audio"), exist_ok=True); fs = 48000; trials, key = [], []
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", lab.corpus_path("user"), "-vn", "-ac", "1", "-ar", str(fs), "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    for li, db in enumerate(AUDIO_LEVELS_DB):
        for k in range(3):
            start = int((2 + 12 * k) * fs); seg = x[start:start + 12 * fs]
            y = AM.embed(seg, fs, payload.pack(int(rng.integers(0, 1 << 28))), f"kit-a{k}", db)
            peak = max(np.abs(seg).max(), np.abs(y).max(), 1.0); a, b = (seg / peak * 0.9), (y / peak * 0.9)
            ta, tb = f"audio/o_{li}_{k}.wav", f"audio/m_{li}_{k}.wav"
            for name, sig in ((ta, a), (tb, b)):
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(fs), "-ac", "1", "-i", "-", "-t", "8", "-c:a", "pcm_s16le", os.path.join(out, name)], input=sig[: 8 * fs].astype(np.float32).tobytes(), check=True)
            xis = str(rng.choice(["A", "B"])); tid = f"a{li}_{k}"
            trials.append({"id": tid, "kind": "audio_abx", "A": ta, "B": tb, "X": ta if xis == "A" else tb})
            key.append({"id": tid, "kind": "audio_abx", "level": f"audio_{db:g}dB", "x_is": xis})
    return trials, key


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--seed", type=int, default=7); ap.add_argument("--video-only", action="store_true"); a = ap.parse_args()
    rng = np.random.default_rng(a.seed); os.makedirs(a.out, exist_ok=True)
    vt, vk = build_video(a.out, rng); at, ak = ([], []) if a.video_only else build_audio(a.out, rng)
    json.dump({"video": vt, "audio": at}, open(os.path.join(a.out, "trials.json"), "w"))
    json.dump({"trials": vk + ak, "seed": a.seed}, open(os.path.join(a.out, "key.json"), "w"))
    for t in ("index.html", "audio.html"):
        shutil.copy(os.path.join(HERE, t), os.path.join(a.out, t))
    # the participant-facing trials.json carries no condition names (only file names that do not reveal the level for left/right assignment is
    # still guessable from file names, so rename media to opaque ids)
    opaque = {}
    for t in vt:
        for side in ("left", "right"):
            f = t[side]; opaque.setdefault(f, "media/m%03d.mp4" % len(opaque))
    for old, new in opaque.items():
        os.replace(os.path.join(a.out, old), os.path.join(a.out, new))
    for t in vt:
        t["left"], t["right"] = opaque[t["left"]], opaque[t["right"]]
    json.dump({"video": vt, "audio": at}, open(os.path.join(a.out, "trials.json"), "w"))
    print("kit written to", a.out, "- give participants everything EXCEPT key.json")


if __name__ == "__main__":
    main()
