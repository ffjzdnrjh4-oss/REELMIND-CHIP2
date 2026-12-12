#!/usr/bin/env python3
"""Exploration (NOT pre-registered): echo hiding as an alternative audio channel to the adopted DSSS marker.

Same payload and FEC as the DSSS marker (48-bit payload, rate-1/2 K=7 soft Viterbi, 108 coded symbols of 0.09 s). One coded bit per 0.09 s segment: bit 1 = an echo at delay D1, bit 0 =
an echo at delay D0 (cross-faded between segments), amplitude a (relative to the host, so the watermark level is 20 log10 a dB re host RMS).
Detector: real cepstrum of each segment (log magnitude spectrum, Hann window); soft value z = (c[D1] - c[D0]) / (sqrt(2) * sd of c over neighbouring quefrencies).
ORACLE SYNCHRONISATION (the layout start is known): optimistic for echo hiding, which has no sync mechanism here.
Hosts and codecs as in EXP-044/047 (local corpus, outside the repo). Output: results.json + printed table."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT)
import numpy as np
from reelmind_chip import payload, fec, audio_codecs, audio_v2 as A2
FS = 48000; L = int(round(0.09 * FS)); D0, D1 = 40, 64; CID = 5150
HOSTS = ["user_a", "user_b", "speech_a", "speech_b", "flite", "tonal", "pink"]; CODECS = ["none", "aac64", "mp3_64", "opus24"]; AMPS = [0.30, 0.20, 0.14, 0.10, 0.07, 0.05]


def embed(x, coded, a, start):
    y = x.copy(); n = len(coded)
    m1 = np.zeros(len(x)); 
    for k, b in enumerate(coded):
        m1[start + k * L:start + (k + 1) * L] = float(b)
    ker = np.hanning(257); ker /= ker.sum(); m1 = np.convolve(m1, ker, mode="same")                         # smooth switching between the two echo delays
    act = np.zeros(len(x)); act[start:start + n * L] = 1.0; act = np.convolve(act, ker, mode="same")
    d1 = np.concatenate([np.zeros(D1), x[:-D1]]); d0 = np.concatenate([np.zeros(D0), x[:-D0]])
    return y + a * act * (m1 * d1 + (1 - m1) * d0)


def soft(y, start, n):
    z = np.zeros(n); w = np.hanning(L)
    q = np.arange(20, 120); q = q[(np.abs(q - D0) > 3) & (np.abs(q - D1) > 3)]
    for k in range(n):
        s = y[start + k * L:start + (k + 1) * L] * w
        S = np.abs(np.fft.rfft(s)) + 1e-9
        c = np.fft.irfft(np.log(S))
        sd = np.std(c[q])
        z[k] = (c[D1] - c[D0]) / (np.sqrt(2) * sd + 1e-12)
    return z


def main():
    bits = payload.pack(CID); coded = fec.encode(np.asarray(bits, dtype=np.int8)); start = int(0.7 * FS); rows = []
    for h in HOSTS:
        x = np.fromfile(f"/tmp/aud_corpus/{h}.f32", dtype=np.float32).astype(np.float64)
        for a in AMPS:
            y = embed(x, coded, a, start)
            for c in CODECS:
                yc = y if c == "none" else audio_codecs.roundtrip(y, FS, c)
                z = soft(yc, start, len(coded))
                _, ok, cid = (lambda zz: (None, *A2.decode_z(zz)[1:]))(z)                       # decode_z expects z>0 -> coded bit 1: same convention here
                rows.append(dict(host=h, a=a, codec=c, ok=bool(ok and cid == CID), ber=float(np.mean((z > 0) != (coded > 0))), mean_abs_z=float(np.mean(np.abs(z)))))
    json.dump(rows, open(os.path.join(HERE, "results.json"), "w"), indent=0)
    print("amp  level_dB  " + "  ".join(f"{c:>7}" for c in CODECS) + "   (exact recovery /7 hosts; mean BER in brackets)")
    for a in AMPS:
        cells = []
        for c in CODECS:
            g = [r for r in rows if r["a"] == a and r["codec"] == c]
            cells.append(f"{sum(r['ok'] for r in g)}/{len(g)}({np.mean([r['ber'] for r in g]):.2f})")
        print(f"{a:4.2f} {20 * np.log10(a):7.1f}   " + "  ".join(f"{v:>10}" for v in cells))


if __name__ == "__main__":
    main()
