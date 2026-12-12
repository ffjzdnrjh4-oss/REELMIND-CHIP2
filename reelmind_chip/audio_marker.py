"""Audio-channel marker (prototype, Architecture A2). Same payload/FEC as the video marker, carried by direct-sequence spread
spectrum in the 500-4000 Hz band: one band-limited key-derived PN burst per coded symbol, sign = symbol, amplitude following the
host's local RMS (a crude masking rule), preceded by a known preamble used for synchronisation by cross-correlation.
Blind detector (needs the key and the sample rate, not the original). Mono float signals; apply to each channel of a stereo track.
Audibility is NOT established: the reported SNR is an objective number, not a listening test."""
import hashlib
import numpy as np
from . import fec, payload

BAND = (500.0, 4000.0)
N_PRE = 8


def _rng(key, tag):
    return np.random.default_rng(int.from_bytes(hashlib.sha256(f"{key}|audio1|{tag}".encode()).digest()[:8], "little"))


def _burst(key, tag, L, fs):
    x = _rng(key, tag).standard_normal(L)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(L, 1.0 / fs)
    X[(f < BAND[0]) | (f > BAND[1])] = 0
    y = np.fft.irfft(X, L)
    return y / np.sqrt(np.mean(y ** 2))


def _local_rms(x, win):
    c = np.cumsum(np.concatenate([[0.0], x.astype(np.float64) ** 2]))
    n = len(x)
    i0 = np.clip(np.arange(n) - win // 2, 0, n); i1 = np.clip(np.arange(n) + win // 2, 0, n)
    return np.sqrt(np.maximum((c[i1] - c[i0]) / np.maximum(i1 - i0, 1), 0.0))


def layout_len(fs, sym_s, fec_on=True):
    L = int(round(sym_s * fs))
    return L, (N_PRE + (fec.coded_len(payload.NBITS) if fec_on else payload.NBITS)) * L


def embed(x, fs, bits, key, strength_db=-16.0, sym_s=0.09, start=0):
    """x: mono float array; returns the marked float32 array. NOT clipped: decoded lossy audio can exceed full scale (the user's AAC
    source peaks at 1.45), and clipping here would distort the host independently of the marker (the flaw that biased EXP-023/024's SNR
    column). The caller decides how to clip at export."""
    L, total = layout_len(fs, sym_s)
    if start + total > len(x):
        raise ValueError(f"signal too short: need {total / fs:.1f} s of audio after the start")
    coded = fec.encode(np.asarray(bits, dtype=np.int8))
    syms = np.concatenate([np.ones(N_PRE), 2.0 * coded - 1.0])
    seg = np.concatenate([_burst(key, f"s{k}", L, fs) * syms[k] for k in range(len(syms))])
    env = np.maximum(_local_rms(x[start:start + total], int(0.05 * fs)), 0.1 * np.sqrt(np.mean(x ** 2)) + 1e-6)
    y = x.astype(np.float64).copy()
    y[start:start + total] += 10 ** (strength_db / 20.0) * env * seg
    return y.astype(np.float32)


def snr_db(x, y):
    """Host-to-watermark energy ratio in dB (y - x is the added watermark when embed() is used without clipping)."""
    d = y.astype(np.float64) - x.astype(np.float64)
    return float(10 * np.log10(np.sum(x.astype(np.float64) ** 2) / max(np.sum(d ** 2), 1e-30)))


def detect(y, fs, key, sym_s=0.09, max_lag_s=2.0, expected_start=0):
    """Returns dict(detected, content_id, lag, mean_abs_z). The lag (start offset in samples) is found with the preamble."""
    L, total = layout_len(fs, sym_s)
    y = y.astype(np.float64)
    pre = np.concatenate([_burst(key, f"s{k}", L, fs) for k in range(N_PRE)])
    lo, hi = max(0, expected_start - int(max_lag_s * fs)), min(len(y) - total, expected_start + int(max_lag_s * fs))
    if hi < lo:
        return {"detected": False, "content_id": None, "lag": None, "mean_abs_z": 0.0}
    seg = y[lo:hi + len(pre)]
    n = 1 << int(np.ceil(np.log2(len(seg) + len(pre))))
    cc = np.fft.irfft(np.fft.rfft(seg, n) * np.conj(np.fft.rfft(pre, n)), n)[: hi - lo + 1]
    lag = lo + int(np.argmax(np.abs(cc)))
    z = np.empty(fec.coded_len(payload.NBITS))
    for k in range(len(z)):
        a = lag + (N_PRE + k) * L
        w = y[a:a + L]
        z[k] = float(np.dot(w, _burst(key, f"s{N_PRE + k}", L, fs)) / (np.sqrt(L) * (np.sqrt(np.mean(w ** 2)) + 1e-12)))
    bits = fec.decode_soft(-z)
    u = payload.unpack(bits)
    ok = bool(u["crc_ok"] and u["version"] == payload.VERSION)
    return {"detected": ok, "content_id": int(u["content_id"]) if ok else None, "lag": lag, "mean_abs_z": float(np.mean(np.abs(z))), "bits": bits}
