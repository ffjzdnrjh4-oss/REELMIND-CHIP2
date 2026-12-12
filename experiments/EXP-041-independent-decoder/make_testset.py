#!/usr/bin/env python3
"""Build the BLINDED test set for the independent (clean-room) decoder. Files + manifest (keys, canvas) go to /tmp/indep/testset;
ground truth (ids) goes to /tmp/.indep_truth/truth.json and is NOT shown to the implementer. Media never enter the repository."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, audio_v2 as A2
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
import importlib.util
_s = importlib.util.spec_from_file_location("e34run", os.path.join(ROOT, "experiments", "EXP-034-audio-whitened", "run.py")); E34 = importlib.util.module_from_spec(_s); _s.loader.exec_module(E34)
OUT = "/tmp/indep/testset"; TRUTH = "/tmp/.indep_truth"; SRC = "/tmp/exp029"; AUD = "/tmp/aud_corpus"; FS = 48000
os.makedirs(OUT, exist_ok=True); os.makedirs(TRUTH, exist_ok=True)
rng = np.random.default_rng(41)
VID = [  # name, src, start, transform ('export' = crf18 only), role
    ("V01", "user", 12, "none", "marked"), ("V02", "user", 22, "crf28", "marked"), ("V03", "cockatoo", 0.5, "crf33", "marked"), ("V04", "bbb", 0.2, "scale75_crf28", "marked"),
    ("V05", "bikes", 3.5, "crf28", "marked"), ("V06", "user", 12, "abr_x0.667_800k", "marked"), ("V07", "user", 22, "crf36", "marked"), ("V08", "cockatoo", 0.5, "fps24_crf28", "marked"),
    ("V09", "bbb", 0.2, "crf33", "marked"), ("V10", "bikes", 3.5, "scale75_crf28", "marked"), ("V11", "user", 22, "none", "marked"), ("V12", "bbb", 0.2, "crf28", "marked"),
    ("V13", "bbb", 0.2, "crf28", "unmarked"), ("V14", "user", 12, "crf28", "wrongkey"),
]
AUDS = [  # name, host, level_dB, codec, role
    ("A01", "user_a", -26, "aac64", "marked"), ("A02", "flite", -26, "aac64", "marked"), ("A03", "tonal", -26, "mp3_64", "marked"), ("A04", "speech_a", -20, "aac64", "marked"),
    ("A05", "speech_b", -26, "none", "marked"), ("A06", "user_b", -26, "aac128", "marked"), ("A07", "flite", -32, "aac64", "marked"), ("A08", "tonal", -32, "aac128", "marked"),
    ("A09", "user_a", -26, "aac64", "unmarked"), ("A10", "flite", -26, "aac64", "wrongkey"),
]
man, truth = {"video": [], "audio": []}, {"video": {}, "audio": {}}
for name, src, st, tf, role in VID:
    canvas = lab.native_canvas(src); W, H = canvas; cid = int(rng.integers(0, 1 << 28)); key = f"indep-key-{name}-{int(rng.integers(1 << 30))}"
    p = Params(method="ss", strength=8.0, key=key, width=W, height=H, n_pos=10, masking=True, temporal="static", fec=True, mask_floor=0.05)
    bits = payload.pack(cid); tmp = f"/tmp/indep/_{name}.mp4"
    if role == "unmarked": subprocess.run(["cp", f"{SRC}/unmarked_{src}_{st}.mp4", tmp], check=True)
    else: lab.mark_clip(f"{SRC}/clip_{src}_{st}.mp4", tmp, lambda y, i: embed_frame(y, bits, p, i), W, H, crf=18)
    dst = os.path.join(OUT, f"{name}.mp4")
    if tf == "none": os.replace(tmp, dst)
    else: lab.apply_panel(tf, tmp, dst); os.remove(tmp)
    giv = key if role != "wrongkey" else f"indep-wrong-{name}"
    man["video"].append({"file": f"{name}.mp4", "key": giv, "canvas": [W, H]})
    truth["video"][name] = {"id": cid if role == "marked" else None, "role": role, "src": src, "start": st, "transform": tf, "true_key": key}
for name, host, lv, codec, role in AUDS:
    x = np.fromfile(os.path.join(AUD, host + ".f32"), dtype=np.float32).astype(np.float64); cid = int(rng.integers(0, 1 << 28)); key = f"indep-akey-{name}-{int(rng.integers(1 << 30))}"
    y = x.copy() if role == "unmarked" else A2.embed(x, FS, payload.pack(cid), key, float(lv), 0.0).astype(np.float64)
    y = np.clip(y, -1, 1)
    raw = os.path.join("/tmp/indep", f"_{name}.f32"); y.astype("<f4").tofile(raw)
    ext = {"none": "wav", "aac64": "m4a", "aac128": "m4a", "mp3_64": "mp3"}[codec]
    enc = {"none": ["-c:a", "pcm_s16le"], "aac64": ["-c:a", "aac", "-b:a", "64k"], "aac128": ["-c:a", "aac", "-b:a", "128k"], "mp3_64": ["-c:a", "libmp3lame", "-b:a", "64k"]}[codec]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(FS), "-ac", "1", "-i", raw] + enc + [os.path.join(OUT, f"{name}.{ext}")], check=True); os.remove(raw)
    giv = key if role != "wrongkey" else f"indep-wrong-{name}"
    man["audio"].append({"file": f"{name}.{ext}", "key": giv, "sample_rate_hz": FS})
    truth["audio"][name] = {"id": cid if role == "marked" else None, "role": role, "host": host, "level_db": lv, "codec": codec, "true_key": key}
json.dump(man, open(os.path.join(OUT, "manifest.json"), "w"), indent=1); json.dump(truth, open(os.path.join(TRUTH, "truth.json"), "w"), indent=1)
print(len(man["video"]), "video,", len(man["audio"]), "audio files; manifest at", OUT)
