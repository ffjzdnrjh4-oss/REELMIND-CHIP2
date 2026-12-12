"""Self-test of audio sync with offsets (own embedder written from spec section 4)."""
import sys, subprocess, os, json
sys.path.insert(0, "/tmp/indep/decoders")
import numpy as np
from chip_common import *
from audio_decoder import decode_audio
fs = 48000; L = 4320; LAY = 116 * L
def make_w(key, cid):
    cb = conv_encode(payload_bits(cid))
    syms = [1] * 8 + [2 * b - 1 for b in cb]
    return np.concatenate([s * audio_burst(key, k) for k, s in enumerate(syms)])
def host(rng, n):
    # coloured, amplitude-modulated noise + tones, speech-like
    x = rng.standard_normal(n)
    X = np.fft.rfft(x); f = np.fft.rfftfreq(n, 1 / fs)
    X *= 1.0 / np.sqrt(1 + (f / 300.0) ** 2); x = np.fft.irfft(X, n)
    t = np.arange(n) / fs
    x *= (0.3 + 0.7 * np.abs(np.sin(2 * np.pi * 0.7 * t))) * (1 + np.sin(2 * np.pi * 3.1 * t) ** 2)
    x += 0.2 * np.sin(2 * np.pi * 440 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.3 * t))
    return x / np.sqrt(np.mean(x ** 2)) * 0.1
def embed(h, w, offset, level_db, repeat):
    n = len(h); full = np.zeros(n)
    # layout starts at 'offset' samples (can be negative); repeats back to back
    k = 0
    while True:
        s = offset + k * LAY
        if s >= n: break
        a = max(s, 0); b = min(s + len(w), n)
        if b > a: full[a:b] = w[a - s:b - s]
        k += 1
        if not repeat: break
    # also previous repeat if offset > 0 and repeat
    if repeat:
        s = offset - LAY
        a = max(s, 0); b = min(s + len(w), n)
        if b > a: full[a:b] = w[a - s:b - s]
    wnd = int(0.05 * fs)
    loc = np.sqrt(np.convolve(h ** 2, np.ones(wnd) / wnd, mode="same"))
    env = np.maximum(loc, 0.1 * np.sqrt(np.mean(h ** 2)) + 1e-6)
    return h + 10 ** (level_db / 20) * env * full
def run(offset_s, level_db, repeat, codec, key="synth-key", cid=7654321, seed=1):
    rng = np.random.default_rng(seed)
    n = 14 * fs
    h = host(rng, n)
    m = embed(h, make_w(key, cid), int(offset_s * fs), level_db, repeat)
    raw = np.clip(m, -1, 1).astype("<f4").tobytes()
    out = "/tmp/indep/work/synth.%s" % codec
    args = {"m4a": ["-c:a", "aac", "-b:a", "64k"], "mp3": ["-c:a", "libmp3lame", "-b:a", "64k"], "wav": []}[codec]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", "48000", "-ac", "1", "-i", "-"] + args + [out], input=raw, check=True)
    ok, got, note = decode_audio(out, key, fs)
    return ok, got == cid if ok else None, note
if __name__ == "__main__":
    for off, lvl, rep, codec in [(0, -34, False, "m4a"), (1.7, -34, False, "m4a"), (-1.3, -34, True, "m4a"), (-2.0, -34, True, "m4a"),
                                 (-1.0, -34, False, "m4a"), (2.0, -40, True, "mp3"), (0.5, -44, False, "m4a"), (-0.5, -30, True, "wav")]:
        print(off, lvl, rep, codec, run(off, lvl, rep, codec), flush=True)
