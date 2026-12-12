#!/usr/bin/env python3
"""Build the blinded test set for EXP-041b. Output: /tmp/indep2/testset (+manifest.json, no roles) and /tmp/.indep2_truth/truth.json.
Needs the clips of EXP-029 (/tmp/exp029) and EXP-042 (/tmp/exp042) and the audio hosts (/tmp/aud_corpus, /tmp/aud_corpus2). Media never enter the repository."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, audio_v2 as A2
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
OUT = "/tmp/indep2/testset"; TRUTH = "/tmp/.indep2_truth"; FS = 48000
os.makedirs(OUT, exist_ok=True); os.makedirs(TRUTH, exist_ok=True)
rng = np.random.default_rng(4141)
def clip(src, st):
    for d in ("/tmp/exp042", "/tmp/exp029"):
        c, u = f"{d}/clip_{src}_{st}.mp4", f"{d}/unmarked_{src}_{st}.mp4"
        if os.path.exists(c) and os.path.exists(u): return c, u
    raise FileNotFoundError((src, st))
VID = [  # src, start, transform, alpha, role
    ("user", 12, "none", 8, "marked"), ("user", 22, "crf36", 8, "marked"), ("cockatoo", 0.5, "crf33", 8, "marked"), ("bbb", 0.2, "scale75_crf28", 8, "marked"),
    ("bikes", 3.5, "abr_x0.667_800k", 8, "marked"), ("car", 2, "crf33", 8, "marked"), ("pbc", 5, "crf36", 8, "marked"), ("classroom", 4, "crf28", 8, "marked"),
    ("store", 5, "scale75_crf28", 8, "marked"), ("fruit", 5, "abr_x0.667_800k", 8, "marked"), ("faces", 5, "fps24_crf28", 8, "marked"), ("bolt", 3, "crf33", 8, "marked"),
    ("car", 14, "abr_x0.5_400k", 6, "marked"), ("store", 40, "crf36", 6, "marked"), ("fruit", 35, "crf28", 6, "marked"), ("classroom", 20, "scale75_crf28", 6, "marked"),
    ("car", 2, "crf28", 8, "unmarked"), ("pbc", 5, "crf33", 8, "unmarked"), ("classroom", 4, "scale75_crf28", 8, "unmarked"), ("store", 5, "crf28", 8, "unmarked"), ("user", 12, "crf33", 8, "unmarked"),
    ("faces", 5, "crf28", 8, "wrongkey"), ("fruit", 5, "crf33", 8, "wrongkey"), ("user", 22, "crf28", 8, "wrongkey"), ("bbb", 0.2, "crf33", 8, "wrongkey"), ("bolt", 3, "crf36", 8, "unmarked"),
]
AUD = [  # host, level_dB, codec, start_s, repeats, trim_s, role
    ("user_a", -32, "aac64", 0.0, 1, 0, "marked"), ("speech_a", -32, "aac64", 1.3, 1, 0, "marked"), ("flite_awb", -32, "mp3_64", 0.4, 1, 0, "marked"), ("tonal", -38, "aac64", 2.0, 1, 0, "marked"),
    ("speech_c", -32, "aac128", 0.9, 1, 0, "marked"), ("user_c", -38, "aac64", 0.0, 1, 0, "marked"), ("music_synth", -32, "none", 1.7, 1, 0, "marked"), ("bbb_loop", -32, "aac64", 0.5, 1, 0, "marked"),
    ("flite_kal", -32, "opus24", 0.0, 1, 0, "marked"), ("user_long", -32, "aac64", 0.6, 2, 0, "marked"), ("speech_long", -38, "aac64", 1.1, 2, 0, "marked"),
    ("user_long", -32, "aac64", 0.5, 2, 3.0, "marked"), ("speech_long", -32, "mp3_64", 0.5, 2, 3.0, "marked"), ("speech_b", -44, "aac64", 0.0, 1, 0, "marked"),
    ("user_b", -32, "aac64", 0.0, 1, 0, "unmarked"), ("flite_rms", -32, "aac64", 0.0, 1, 0, "unmarked"), ("crowd", -32, "mp3_64", 0.0, 1, 0, "unmarked"), ("user_long", -32, "aac64", 0.0, 1, 0, "unmarked"),
    ("speech_long", -32, "aac64", 0.0, 1, 0, "unmarked"), ("babble", -32, "aac64", 0.0, 1, 0, "unmarked"),
    ("speech_a", -32, "aac64", 0.5, 1, 0, "wrongkey"), ("flite", -32, "aac64", 0.0, 1, 0, "wrongkey"), ("user_a", -38, "aac64", 1.0, 1, 0, "wrongkey"), ("tonal", -32, "mp3_64", 0.0, 1, 0, "wrongkey"),
]
def rkey(tag): return f"indep2-{tag}-{int(rng.integers(1 << 40)):012x}"
vid_items = [(i, v) for i, v in enumerate(VID)]; aud_items = [(i, a) for i, a in enumerate(AUD)]
order_v = rng.permutation(len(vid_items)); order_a = rng.permutation(len(aud_items))
man, truth = {"video": [], "audio": []}, {"video": {}, "audio": {}}
for n, idx in enumerate(order_v):
    src, st, tf, alpha, role = VID[idx]; name = f"V{n + 1:02d}"; canvas = lab.native_canvas(src); W, H = canvas
    cid = int(rng.integers(0, 1 << 28)); key = rkey("v"); given = key if role != "wrongkey" else rkey("v")
    cp, up = clip(src, st); tmp = f"/tmp/indep2/_{name}.mp4"
    if role == "unmarked": subprocess.run(["cp", up, tmp], check=True)
    else:
        p = Params(method="ss", strength=float(alpha), key=key, width=W, height=H, n_pos=10, masking=True, temporal="static", fec=True, mask_floor=0.05); bits = payload.pack(cid)
        lab.mark_clip(cp, tmp, lambda y, i, p=p, bits=bits: embed_frame(y, bits, p, i), W, H, crf=18)
    dst = os.path.join(OUT, f"{name}.mp4")
    if tf == "none": os.replace(tmp, dst)
    else: lab.apply_panel(tf, tmp, dst); os.remove(tmp)
    man["video"].append({"file": f"{name}.mp4", "key": given, "canvas": [W, H]})
    truth["video"][name] = {"id": cid if role == "marked" else None, "role": role, "src": src, "start": st, "transform": tf, "alpha": alpha, "true_key": key, "given_key": given}
for n, idx in enumerate(order_a):
    host, lv, codec, start, rep, trim, role = AUD[idx]; name = f"A{n + 1:02d}"
    d = "/tmp/aud_corpus2" if os.path.exists(f"/tmp/aud_corpus2/{host}.f32") else "/tmp/aud_corpus"
    x = np.fromfile(f"{d}/{host}.f32", dtype=np.float32).astype(np.float64); cid = int(rng.integers(0, 1 << 28)); key = rkey("a"); given = key if role != "wrongkey" else rkey("a")
    y = x.copy() if role == "unmarked" else A2.embed(x, FS, payload.pack(cid), key, float(lv), 0.0, start=int(start * FS), repeats=rep).astype(np.float64)
    y = np.clip(y, -1, 1)
    if trim: y = y[int(trim * FS):]
    raw = f"/tmp/indep2/_{name}.f32"; np.clip(y, -1, 1).astype("<f4").tofile(raw)      # single-generation encode of the pre-codec signal (like one upload)
    ext = {"none": "wav", "aac64": "m4a", "aac128": "m4a", "mp3_64": "mp3", "opus24": "opus"}[codec]
    enc = {"none": ["-c:a", "pcm_s16le"], "aac64": ["-c:a", "aac", "-b:a", "64k"], "aac128": ["-c:a", "aac", "-b:a", "128k"], "mp3_64": ["-c:a", "libmp3lame", "-b:a", "64k"], "opus24": ["-c:a", "libopus", "-b:a", "24k"]}[codec]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(FS), "-ac", "1", "-i", raw] + enc + [os.path.join(OUT, f"{name}.{ext}")], check=True); os.remove(raw)
    man["audio"].append({"file": f"{name}.{ext}", "key": given, "sample_rate_hz": FS})
    truth["audio"][name] = {"id": cid if role == "marked" else None, "role": role, "host": host, "level_db": lv, "codec": codec, "start_s": start, "repeats": rep, "trim_s": trim, "true_key": key, "given_key": given}
json.dump(man, open(os.path.join(OUT, "manifest.json"), "w"), indent=1); json.dump(truth, open(os.path.join(TRUTH, "truth.json"), "w"), indent=1)
print(len(man["video"]), "video,", len(man["audio"]), "audio files; manifest at", OUT)
