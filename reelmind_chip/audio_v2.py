"""Audio marker v2 (lab). Same payload / FEC / burst layout as audio_marker.py (v1), plus
 (a) optional SPECTRAL SHAPING (beta): the watermark's power is redistributed across the 500-4000 Hz band in proportion to (masking threshold)^beta
     of the host, frame by frame (total power per frame unchanged, so the loudness rule env*level is the same as v1);
 (b) a detector that returns per-symbol statistics z (so closed-set identification / null calibration can be used) and can use a
     WHITENED matched filter: STFT cross-correlation weighted by 1 / (smoothed power of the received signal), which down-weights loud tonal host components
     (matched filter for coloured noise). The detector estimates the shaping from the RECEIVED signal (host + small watermark), so it stays blind.
 Audibility is judged only by perceptual.audio_audibility (an unvalidated proxy) - not a listening test. Mono float signals."""
import numpy as np
from . import fec, payload, perceptual
from .audio_marker import _burst, _local_rms, layout_len, N_PRE, BAND

NFFT, HOP = 1024, 512
_WIN = np.sqrt(np.hanning(NFFT + 1)[:-1])            # sqrt-Hann at 50 % overlap: perfect reconstruction


def _stft(x):
    n = 1 + (len(x) - NFFT) // HOP
    idx = np.arange(NFFT)[None, :] + HOP * np.arange(n)[:, None]
    return np.fft.rfft(x[idx] * _WIN[None, :], axis=1)


def _istft(X, length):
    out = np.zeros(length + NFFT)
    fr = np.fft.irfft(X, NFFT, axis=1) * _WIN[None, :]
    for i in range(X.shape[0]):
        out[i * HOP:i * HOP + NFFT] += fr[i]
    return out[:length]


def _band(fs):
    f = np.fft.rfftfreq(NFFT, 1.0 / fs)
    return f, (f >= BAND[0]) & (f <= BAND[1])


def shape_gain(H, fs, beta):
    """Amplitude shaping A (frames x bins), mean-square 1 inside the band per frame. H: STFT of the (host or received) signal."""
    f, band = _band(fs)
    A = np.ones(H.shape)
    if beta <= 0:
        return A
    P = np.abs(H) ** 2
    for i in range(P.shape[0]):
        thr = perceptual.masking_threshold_bins(P[i], f)
        a = np.maximum(thr, 1e-20) ** (beta / 2.0)
        A[i] = a / np.sqrt(np.mean(a[band] ** 2) + 1e-30)
    return A


def _unsigned_bursts(key, fs, sym_s, first, count):
    L, _ = layout_len(fs, sym_s)
    return np.concatenate([_burst(key, f"s{k}", L, fs) for k in range(first, first + count)])


def embed(x, fs, bits, key, level_db=-26.0, beta=0.0, sym_s=0.09, start=0):
    L, total = layout_len(fs, sym_s)
    if start + total > len(x):
        raise ValueError("signal too short")
    coded = fec.encode(np.asarray(bits, dtype=np.int8))
    syms = np.concatenate([np.ones(N_PRE), 2.0 * coded - 1.0])
    w = np.concatenate([_burst(key, f"s{k}", L, fs) * syms[k] for k in range(len(syms))])
    host = x[start:start + total].astype(np.float64)
    if beta > 0:
        A = shape_gain(_stft(host), fs, beta)
        W = _stft(w)
        w2 = _istft(W * A[: W.shape[0]], total)
        w = w2 / (np.sqrt(np.mean(w2 ** 2)) + 1e-12)
    env = np.maximum(_local_rms(host, int(0.05 * fs)), 0.1 * np.sqrt(np.mean(x ** 2)) + 1e-6)
    y = x.astype(np.float64).copy()
    y[start:start + total] += 10 ** (level_db / 20.0) * env * w
    return y.astype(np.float32)


def _weights(Y, smooth=9):
    P = np.abs(Y) ** 2
    k = np.ones(smooth) / smooth
    Ps = np.apply_along_axis(lambda r: np.convolve(r, k, mode="same"), 1, P)
    if Y.shape[0] > 2:
        Ps = (np.vstack([Ps[:1], Ps[:-1]]) + Ps + np.vstack([Ps[1:], Ps[-1:]])) / 3.0
    return 1.0 / (Ps + 1e-9 * Ps.max() + 1e-30)


def _stats_at(y, fs, keys, lag, beta, whiten, sym_s, nsym_total, first=0):
    """z for symbols first..first+nsym_total-1 of the layout (preamble symbols are indices 0..N_PRE-1; data N_PRE..), for each key in `keys`
    (a string or a list; decoy keys give the null statistics of the same file at the same lag). Returns one array for a string key, else a list."""
    single = isinstance(keys, str)
    keys = [keys] if single else list(keys)
    L, total = layout_len(fs, sym_s)
    f, band = _band(fs)
    seg = y[lag:lag + total]
    if len(seg) < total:
        return None
    Yfull = _stft(seg)
    A = shape_gain(Yfull, fs, beta) if beta > 0 else np.ones(Yfull.shape)
    nsyms = N_PRE + fec.coded_len(payload.NBITS)
    Wt = _weights(Yfull) if whiten else np.ones(Yfull.shape) / (np.mean(np.abs(Yfull) ** 2) + 1e-30)
    out = []
    for key in keys:
        R = _stft(_unsigned_bursts(key, fs, sym_s, 0, nsyms))
        nf = min(Yfull.shape[0], R.shape[0])
        Yb, Rb, Ab, Wb = Yfull[:nf][:, band], R[:nf][:, band], A[:nf][:, band], Wt[:nf][:, band]
        Rb = Rb * Ab
        num_f = np.real(np.sum(Wb * np.conj(Rb) * Yb, axis=1))
        den_f = np.sum(Wb * np.abs(Rb) ** 2, axis=1)
        z = np.zeros(nsym_total)
        for j in range(nsym_total):
            k = first + j
            i0 = int(np.ceil(k * L / HOP)); i1 = int(np.floor(((k + 1) * L - NFFT) / HOP))
            if i1 < i0 or i1 >= nf:
                continue
            sl = slice(i0, i1 + 1)
            z[j] = num_f[sl].sum() / (np.sqrt(den_f[sl].sum()) + 1e-30)
        out.append(z)
    return out[0] if single else out


def _cands(y, fs, key, sym_s, max_lag_s, expected_start, ncand=6, global_whiten=True):
    L, total = layout_len(fs, sym_s)
    pre = _unsigned_bursts(key, fs, sym_s, 0, N_PRE)
    lo, hi = max(0, expected_start - int(max_lag_s * fs)), min(len(y) - total, expected_start + int(max_lag_s * fs))
    if hi < lo:
        return []
    seg = y[lo:hi + len(pre)]
    n = 1 << int(np.ceil(np.log2(len(seg) + len(pre))))
    S, Pf = np.fft.rfft(seg, n), np.fft.rfft(pre, n)
    if global_whiten:
        ps = np.abs(S) ** 2
        k = np.ones(101) / 101
        ps = np.convolve(ps, k, mode="same")
        S2 = S / np.sqrt(ps + 1e-12 * ps.max() + 1e-30)
    else:
        S2 = S
    cc = np.abs(np.fft.irfft(S2 * np.conj(Pf), n)[: hi - lo + 1])
    out = []
    c = cc.copy()
    for _ in range(ncand):
        i = int(np.argmax(c))
        if c[i] <= 0:
            break
        out.append(lo + i)
        c[max(0, i - 200):i + 200] = 0
    return out


def symbol_stats(y, fs, key, beta=0.0, whiten=True, sym_s=0.09, max_lag_s=2.0, expected_start=0, ncand=6, decoy_keys=()):
    """Return (z, lag, sync_score) or, if decoy_keys is given, (z, lag, sync_score, [z_decoy...]) at the same lag. z (108,) are coded-symbol
    statistics (z>0 -> coded bit 1). The lag is chosen among the cross-correlation peaks of the preamble by the preamble statistic of the
    STFT detector (sum of z over the 8 known +1 symbols)."""
    y = y.astype(np.float64)
    best = None
    for lag in _cands(y, fs, key, sym_s, max_lag_s, expected_start, ncand):
        zp = _stats_at(y, fs, key, lag, beta, whiten, sym_s, N_PRE, 0)
        if zp is None:
            continue
        sc = float(np.sum(zp))
        if best is None or sc > best[1]:
            best = (lag, sc)
    if best is None:
        return (None, None, None, []) if decoy_keys else (None, None, None)
    nd = fec.coded_len(payload.NBITS)
    zs = _stats_at(y, fs, [key] + list(decoy_keys), best[0], beta, whiten, sym_s, nd, N_PRE)
    return (zs[0], best[0], best[1], zs[1:]) if decoy_keys else (zs[0], best[0], best[1])


def decode_z(z):
    bits = fec.decode_soft(-np.asarray(z))
    u = payload.unpack(bits)
    return bits, bool(u["crc_ok"] and u["version"] == payload.VERSION), int(u["content_id"])
