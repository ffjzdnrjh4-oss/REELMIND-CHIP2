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
# Video levels (names are experimenter-only; participants get opaque file names). Block-DCT spread spectrum at alpha 3/4.5/6/8 (alpha 4.5 is the
# closed-set operating point of EXP-032, alpha 8 the blind-decoder default); "+K12" adds the pilot constellation of EXP-037/043 on top of alpha 8
# (K12_a0.6 = recommendation for 3-s clips, K12_a0.45 = recommendation for clips >= 8 s (EXP-048), K12_a1.0 = robust option); "pilots_only" isolates the pilot visibility (no payload).
LEVELS = {"std_a3": {"alpha": 3.0}, "std_a4.5": {"alpha": 4.5}, "std_a6": {"alpha": 6.0}, "std_a8": {"alpha": 8.0},
          "a8_K12_0.6": {"alpha": 8.0, "pilot": 0.6, "K": 12}, "a8_K12_0.45": {"alpha": 8.0, "pilot": 0.45, "K": 12}, "a8_K12_1.0": {"alpha": 8.0, "pilot": 1.0, "K": 12},
          "pilots_only_K12_0.6": {"alpha": 0.0, "pilot": 0.6, "K": 12}}
# Audio levels, dB re local RMS. -26 = old v1 working point, -32 = EXP-034 v2 default, -38/-44/-50 = EXP-036 sync-limited range; the
# autotune (`--audio-db auto`, EXP-040) lands at about -46 dB on average (range roughly -50...-38 depending on the host), so -44/-50 cover it.
AUDIO_LEVELS_DB = [-50.0, -44.0, -38.0, -32.0, -26.0]


def build_video(out, rng, contents=None):
    os.makedirs(os.path.join(out, "media"), exist_ok=True); trials, key = [], []
    for ci, (src, st) in enumerate([c for c in CONTENTS if contents is None or c[0] in contents]):
        canvas = lab.native_canvas(src); W, H = canvas
        clip = os.path.join(out, f"_clip_{src}.mp4"); lab.make_clip(src, st, 3.0, clip, canvas)
        fps = video_io.probe(clip)["fps"]; unmarked = os.path.join(out, "media", f"{src}_orig.mp4")
        video_io.write_video(video_io.read_frames(clip), unmarked, W, H, fps, crf=18)
        bits = payload.pack(int(rng.integers(0, 1 << 28)))
        for lvl, cfg in LEVELS.items():
            p = Params(key=f"kit-{src}", width=W, height=H, strength=max(cfg["alpha"], 1.0), n_pos=10, masking=True, mask_floor=0.05, fec=True)
            def emb(y, i, p=p, cfg=cfg):
                o = embed_frame(y, bits, p, i) if cfg["alpha"] > 0 else y
                if cfg.get("pilot"):
                    o = np.clip(np.rint(G.embed_pilots(o.astype(np.float32), y, p.key, cfg["pilot"], cfg.get("K", 12), band=(0.075, 0.26))), 0, 255).astype(np.uint8)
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
    """ABX trials: original vs the v2/v1-identical embedding at AUDIO_LEVELS_DB on three host types (music/voice mix, speech, synthetic speech);
    each trial plays 7 s inside the marked 10.4 s layout. Uses the local excerpts built by experiments/EXP-034-audio-whitened/make_sources.py."""
    from reelmind_chip import audio_v2 as A2
    src_dir = "/tmp/aud_corpus"
    if not os.path.exists(os.path.join(src_dir, "user_a.f32")):
        subprocess.run([sys.executable, os.path.join(ROOT, "experiments", "EXP-034-audio-whitened", "make_sources.py")], check=True)
    os.makedirs(os.path.join(out, "audio"), exist_ok=True); fs = 48000; trials, key = [], []
    for li, db in enumerate(AUDIO_LEVELS_DB):
        for si, name in enumerate(("user_a", "speech_a", "flite")):
            x = np.fromfile(os.path.join(src_dir, name + ".f32"), dtype=np.float32).astype(np.float64)
            y = A2.embed(x, fs, payload.pack(int(rng.integers(0, 1 << 28))), f"kit-a{si}", db)
            for j in range(2):
                s0 = int((0.5 + 2.5 * j) * fs); seg, ym = x[s0:s0 + 7 * fs], y[s0:s0 + 7 * fs]
                peak = max(np.abs(seg).max(), np.abs(ym).max(), 1.0); a_, b_ = (seg / peak * 0.9), (ym / peak * 0.9)
                ta, tb = f"audio/o_{li}_{si}_{j}.wav", f"audio/m_{li}_{si}_{j}.wav"
                for nm, sig in ((ta, a_), (tb, b_)):
                    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(fs), "-ac", "1", "-i", "-", "-c:a", "pcm_s16le", os.path.join(out, nm)], input=sig.astype(np.float32).tobytes(), check=True)
                xis = str(rng.choice(["A", "B"])); tid = f"a{li}_{si}_{j}"
                trials.append({"id": tid, "kind": "audio_abx", "A": ta, "B": tb, "X": ta if xis == "A" else tb})
                key.append({"id": tid, "kind": "audio_abx", "level": f"audio_{db:g}dB", "host": name, "x_is": xis})
    return trials, key


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--seed", type=int, default=7); ap.add_argument("--video-only", action="store_true")
    ap.add_argument("--contents", help="comma-separated subset of the lab contents (smoke tests)"); a = ap.parse_args()
    rng = np.random.default_rng(a.seed); os.makedirs(a.out, exist_ok=True)
    vt, vk = build_video(a.out, rng, a.contents.split(",") if a.contents else None); at, ak = ([], []) if a.video_only else build_audio(a.out, rng)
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
    aop = {}
    for t in at:                                           # opaque audio names too (the level index is otherwise visible in the file name)
        for k in ("A", "B"):
            aop.setdefault(t[k], "audio/x%03d.wav" % len(aop))
    for old, new in aop.items():
        os.replace(os.path.join(a.out, old), os.path.join(a.out, new))
    for t in at:
        t["X"] = aop[t["X"]]; t["A"] = aop[t["A"]]; t["B"] = aop[t["B"]]
    json.dump({"video": vt, "audio": at}, open(os.path.join(a.out, "trials.json"), "w"))
    print("kit written to", a.out, "- give participants everything EXCEPT key.json")


if __name__ == "__main__":
    main()
