#!/usr/bin/env python3
"""Clean-room audio marker decoder (EXP-041 independent implementation).

Usage: audio_decoder.py FILE KEY [fs]   -> prints one JSON line

Algorithm
 1. ffmpeg -> mono float32 at fs (48 kHz).
 2. Pre-processing: band-pass 500..4000 Hz (FFT mask), long-term spectral whitening (STFT magnitude divided by the file-average magnitude spectrum, smoothed), then
    window, floored at 10 % of the global RMS) so that host loudness changes do not dominate (the
    embedder scales the marker by the host's local RMS, so this makes the marker level ~constant).
    Optionally also a long-term spectral whitening (see SPEC_WHITEN) - second attempt.
 3. Sync: FFT cross-correlation of the pre-processed signal with the 8-burst preamble template
    (burst_0..burst_7 of the key).  The strongest few positive peaks are candidate layout starts.
 4. Despread: for each of the 108 coded symbols k, z_k = <y[slot], burst_{8+k}>/sqrt(L); if the
    layout is repeated (period 116*L) all complete repeats inside the file are summed.
 5. Soft Viterbi (K=7, 133/171); accept iff CRC16 ok and version==1.
"""
import sys, subprocess, json
import numpy as np
sys.path.insert(0, "/tmp/indep/decoders")
from chip_common import *

def load_audio(path, fs=48000):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-f", "f32le", "-ac", "1", "-ar", str(fs), "-"],
                         capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)

def bandpass(x, fs, lo=500.0, hi=4000.0):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1.0 / fs)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))

def env_norm(y, fs, win=0.05, floor=0.1):
    w = max(1, int(win * fs))
    p = np.convolve(y ** 2, np.ones(w) / w, mode="same")
    g = np.sqrt(np.mean(y ** 2)) + 1e-12
    return y / np.maximum(np.sqrt(p), floor * g)

def spectral_whiten(y, fs, nfft=4096, lo=500.0, hi=4000.0):
    """Divide each STFT frame's in-band spectrum by the long-term (median-smoothed) magnitude
    spectrum, i.e. equalise the host's coloured spectrum; overlap-add synthesis (hann, 50 %)."""
    hop = nfft // 2
    win = np.hanning(nfft)
    n = len(y)
    pad = np.concatenate([np.zeros(hop), y, np.zeros(nfft)])
    nfr = (len(pad) - nfft) // hop + 1
    F = np.stack([np.fft.rfft(pad[i * hop:i * hop + nfft] * win) for i in range(nfr)])
    mag = np.sqrt(np.mean(np.abs(F) ** 2, axis=0)) + 1e-12
    k = 9
    sm = np.convolve(np.pad(mag, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), mode="valid")
    F = F / sm[None, :]
    out = np.zeros(len(pad))
    for i in range(nfr):
        out[i * hop:i * hop + nfft] += np.fft.irfft(F[i], nfft) * win
    return out[hop:hop + n]

def xcorr(y, T):
    """c[lag] = sum_i y[lag+i] T[i], lag = 0 .. len(y)-len(T)."""
    N = len(y) + len(T)
    n = 1 << (N - 1).bit_length()
    c = np.fft.irfft(np.fft.rfft(y, n) * np.conj(np.fft.rfft(T, n)), n)
    return c[: len(y) - len(T) + 1]

def despread(y, start, bursts, L, LAY, repeats):
    """z_k (108,) and the number of slot-observations used per symbol."""
    z = np.zeros(108); cnt = np.zeros(108)
    ms = [0] if not repeats else [-1, 0, 1]
    for m in ms:
        for k in range(108):
            a = start + m * LAY + (8 + k) * L
            if a < 0 or a + L > len(y):
                continue
            z[k] += np.dot(y[a:a + L], bursts[k]) / np.sqrt(L)
            cnt[k] += 1
    return z, cnt

def nc_sync(y, key, fs, L, lo, hi):
    """Non-coherent (sign-agnostic) sync: M(s) = sum_k <y[s+(8+k)L : +L], burst_{8+k}>^2 / L over the
    108 data slots fully inside the signal, for start offsets s in [lo,hi].  Works for starts that are
    negative (preamble cut off).  Returns (offsets, M/n_slots, n_slots)."""
    N = len(y)
    n = 1 << (N + L - 1).bit_length()
    Y = np.fft.rfft(y, n)
    ss = np.arange(lo, hi + 1)
    M = np.zeros(len(ss)); cnt = np.zeros(len(ss))
    for k in range(108):
        b = audio_burst(key, 8 + k, fs)
        c = np.fft.irfft(Y * np.conj(np.fft.rfft(b, n)), n)[: N - L + 1] / np.sqrt(L)
        pos = ss + (8 + k) * L
        v = (pos >= 0) & (pos <= N - L)
        M[v] += c[pos[v]] ** 2
        cnt[v] += 1
    return ss, M / np.maximum(cnt, 1), cnt

def top_peaks(v, sep, n, valid=None):
    v = np.where(valid, v, -np.inf) if valid is not None else v
    order = np.argsort(-v)
    pk = []
    for j in order[:20000]:
        if not np.isfinite(v[j]):
            break
        if all(abs(int(j) - p) > sep for p in pk):
            pk.append(int(j))
        if len(pk) >= n:
            break
    return pk

def decode_audio(path, key, fs=48000):
    L = int(round(0.09 * fs)); LAY = 116 * L
    x = load_audio(path, fs)
    if len(x) < 20 * L:
        return False, None, "audio too short"
    pre = np.concatenate([audio_burst(key, k, fs) for k in range(8)])
    bursts = [audio_burst(key, 8 + k, fs) for k in range(108)]
    ybp = bandpass(x, fs)
    yw = spectral_whiten(ybp, fs)
    preps = [("white+env", lambda: env_norm(yw, fs)), ("env", lambda: env_norm(ybp, fs)),
             ("env+white", lambda: spectral_whiten(env_norm(ybp, fs), fs))]
    tried = 0
    seen = set()
    for pname, mk in preps:
        y = mk()
        cands = []   # (start, source)
        c = xcorr(y, pre)
        sd = np.std(c)
        for p in top_peaks(c, L // 2, 4):
            cands.append((p, f"pre z={c[p]/sd:.1f}"))
            cands.append((p - LAY, f"pre-1rep z={c[p]/sd:.1f}"))
        def try_cands(cands, y):
            nonlocal tried
            for start, src in cands:
                if start < -4 * fs or (pname, start) in seen:
                    continue
                seen.add((pname, start))
                for repeats in (False, True):
                    z, cnt = despread(y, start, bursts, L, LAY, repeats)
                    if np.all(cnt == 0):
                        continue
                    tried += 1
                    ok, ver, cid = check_payload(viterbi_decode(z))
                    if ok:
                        return True, cid, f"prep={pname} sync={src} start={start} ({start/fs:.3f}s) repeats={repeats} slots/sym>={int(cnt.min())}"
            return None
        r = try_cands(cands, y)
        if r:
            return r
        # fallback: non-coherent data-slot sync over -3.5 s .. +4.5 s
        ss, M, cnt = nc_sync(y, key, fs, L, -int(3.5 * fs), int(4.5 * fs))
        ok = cnt >= 60
        pk = top_peaks(M, L // 2, 3, valid=ok)
        r = try_cands([(int(ss[j]), f"nc meanz2={M[j]:.1f}") for j in pk], y)
        if r:
            return r
    return False, None, f"no valid payload (CRC/version) after {tried} sync/despread hypotheses"

if __name__ == "__main__":
    path, key = sys.argv[1], sys.argv[2]
    fs = int(sys.argv[3]) if len(sys.argv) > 3 else 48000
    ok, cid, note = decode_audio(path, key, fs)
    print(json.dumps({"file": path, "detected": ok, "content_id": cid, "notes": note}))
