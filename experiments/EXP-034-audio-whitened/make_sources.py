#!/usr/bin/env python3
"""Build the 14 s, 48 kHz mono float32 audio excerpts used by EXP-034 into /tmp/aud_corpus (local only, never committed).
Real sources come from the local corpus (see experiments/corpus/MANIFEST.json); flite/tonal/pink are generated deterministically."""
import os, subprocess, sys
import numpy as np
FS = 48000; OUT = "/tmp/aud_corpus"; T = 14.0
os.makedirs(OUT, exist_ok=True)
def ff_load(src, ss):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ss), "-t", str(T), "-i", src, "-vn", "-ac", "1", "-ar", str(FS), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float32)
def save(name, x):
    x = np.asarray(x, dtype=np.float32); assert len(x) >= int(T * FS) - 5, (name, len(x))
    x[: int(T * FS)].tofile(os.path.join(OUT, name + ".f32")); print(name, len(x) / FS, "s rms", float(np.sqrt(np.mean(x.astype(np.float64) ** 2))))
save("user_a", ff_load("/tmp/corpus/user.mp4", 3)); save("user_b", ff_load("/tmp/corpus/user.mp4", 20))
save("speech_a", ff_load("/tmp/corpus/speech_diar.wav", 5)); save("speech_b", ff_load("/tmp/corpus/speech_diar.wav", 25))
text = ("The quick brown fox jumps over the lazy dog while the morning light slowly spreads across the quiet valley, and every voice in the village "
        "wakes up to the sound of distant bells, fresh bread, and the soft rhythm of people walking to work along the old stone road.")
raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"flite=text='{text}':voice=slt", "-ac", "1", "-ar", str(FS), "-f", "f32le", "-"], capture_output=True).stdout
fl = np.frombuffer(raw, dtype=np.float32)
if len(fl) < int(T * FS):
    fl = np.tile(np.concatenate([fl, np.zeros(int(0.4 * FS), np.float32)]), int(np.ceil(T * FS / (len(fl) + 0.4 * FS))) + 1)
save("flite", fl)
rng = np.random.default_rng(34); t = np.arange(int(T * FS)) / FS
chords = [(261.63, 329.63, 392.0), (220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (196.0, 246.94, 293.66)]
x = np.zeros_like(t)
for ci in range(int(T // 2) + 1):
    t0 = ci * 2.0; ch = chords[ci % 4]; m = (t >= t0) & (t < t0 + 2.2)
    tt = t[m] - t0; env = np.minimum(tt / 0.05, 1) * np.exp(-tt / 1.2)
    for f0 in ch:
        vib = 1 + 0.003 * np.sin(2 * np.pi * 5.5 * tt)
        for h in range(1, 8):
            x[m] += env * np.sin(2 * np.pi * f0 * h * vib * tt + rng.uniform(0, 6.28)) / h
save("tonal", 0.2 * x / np.max(np.abs(x)))
n = rng.standard_normal(int(T * FS)); X = np.fft.rfft(n); f = np.fft.rfftfreq(len(n), 1 / FS); X[1:] /= np.sqrt(f[1:]); p = np.fft.irfft(X, len(n))
p = p / np.sqrt(np.mean(p ** 2)) * 0.08 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.2 * t) ** 2)
save("pink", p)
