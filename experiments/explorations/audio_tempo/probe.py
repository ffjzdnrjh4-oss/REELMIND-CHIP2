#!/usr/bin/env python3
"""Exploration (NOT pre-registered): how far does the audio v2 detector tolerate a time-scale change of the received audio?
Hosts: user_a, speech_a, tonal (local, outside repo). Level -32 dB (EXP-034/036 default region), no codec, then aac64.
Tempo changes: ffmpeg atempo (pitch-preserving WSOLA, like 'speed' editors) and asetrate+aresample (plain resampling = speed+pitch)."""
import os, subprocess, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
import numpy as np
from reelmind_chip import audio_v2 as a2, payload, fec, audio_codecs
FS = 48000; HOSTS = ["user_a", "speech_a", "tonal"]; LEVEL = -32.0
def tempo(y, how, r):
    f = f"atempo={r}" if how == "atempo" else f"asetrate={int(FS * r)},aresample={FS}"
    p = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "f32le", "-ar", str(FS), "-ac", "1", "-i", "-", "-af", f, "-f", "f32le", "-ar", str(FS), "-ac", "1", "-"], input=y.astype(np.float32).tobytes(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr[-200:])
    return np.frombuffer(p.stdout, dtype=np.float32).astype(np.float64)
def main():
    rng = np.random.default_rng(4343); rows = []
    for h in HOSTS:
        x = np.fromfile(f"/tmp/aud_corpus/{h}.f32", dtype=np.float32).astype(np.float64)
        cid = int(rng.integers(0, 1 << 28)); bits = payload.pack(cid); key = f"tempo-{h}"
        y = a2.embed(x, FS, bits, key, LEVEL)
        for how, rates in (("atempo", [1.0, 0.999, 1.001, 0.99, 1.01, 0.95, 1.05, 1.25]), ("asetrate", [1.0, 0.9999, 1.0001, 0.999, 1.001, 1.01])):
            for r in rates:
                try:
                    yr = y if r == 1.0 else tempo(y, how, r)
                    for codec in ("none", "aac64"):
                        yc = yr if codec == "none" else audio_codecs.roundtrip(yr, FS, codec)
                        z, lag, sc = a2.symbol_stats(yc, FS, key, 0.0, True)
                        ok = False
                        if z is not None:
                            _, valid, got = a2.decode_z(z); ok = bool(valid and got == cid)
                        rows.append(dict(host=h, how=how, rate=r, codec=codec, ok=ok))
                except Exception as e:
                    rows.append(dict(host=h, how=how, rate=r, error=str(e)[:100]))
    json.dump(rows, open(os.path.join(HERE, "results.json"), "w"), indent=0)
    from collections import defaultdict
    t = defaultdict(lambda: [0, 0])
    for r in rows:
        if "ok" in r: t[(r["how"], r["rate"], r["codec"])][1] += 1; t[(r["how"], r["rate"], r["codec"])][0] += r["ok"]
    for k, v in sorted(t.items()): print(k, f"{v[0]}/{v[1]}")
if __name__ == "__main__": main()
