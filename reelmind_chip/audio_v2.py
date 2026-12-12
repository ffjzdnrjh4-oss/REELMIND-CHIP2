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


def max_repeats(n_samples, fs, sym_s=0.09, start=0, cap=4):
    _, total = layout_len(fs, sym_s)
    return int(max(0, min(cap, (n_samples - start) // total)))


def embed(x, fs, bits, key, level_db=-26.0, beta=0.0, sym_s=0.09, start=0, repeats=1):
    """repeats > 1 writes the same 10.4 s layout `repeats` times back to back (use max_repeats() for 'as many as fit'); the detector combines
    the copies (soft sum, +10 log10(n) dB)."""
    L, total = layout_len(fs, sym_s)
    if start + total * max(repeats, 1) > len(x):
        raise ValueError("signal too short")
    coded = fec.encode(np.asarray(bits, dtype=np.int8))
    syms = np.concatenate([np.ones(N_PRE), 2.0 * coded - 1.0])
    w = np.concatenate([_burst(key, f"s{k}", L, fs) * syms[k] for k in range(len(syms))])
    y = x.astype(np.float64).copy()
    floor = 0.1 * np.sqrt(np.mean(x.astype(np.float64) ** 2)) + 1e-6
    w_flat = w
    for c in range(max(repeats, 1)):
        a = start + c * total
        host = x[a:a + total].astype(np.float64)
        w = w_flat
        if beta > 0:
            A = shape_gain(_stft(host), fs, beta)
            W = _stft(w_flat)
            w2 = _istft(W * A[: W.shape[0]], total)
            w = w2 / (np.sqrt(np.mean(w2 ** 2)) + 1e-12)
        env = np.maximum(_local_rms(host, int(0.05 * fs)), floor)
        y[a:a + total] += 10 ** (level_db / 20.0) * env * w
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
    """Candidate layout start lags from the coherent cross-correlation with the 8-symbol preamble (whitened globally)."""
    L, total = layout_len(fs, sym_s)
    pre = _unsigned_bursts(key, fs, sym_s, 0, N_PRE)
    lo, hi = max(0, expected_start - int(max_lag_s * fs)), min(len(y) - total, expected_start + int(max_lag_s * fs))
    if hi < lo:
        return []
    seg = y[lo:hi + len(pre)]
    n = 1 << int(np.ceil(np.log2(len(seg) + len(pre))))
    S, Pf = np.fft.rfft(seg, n), np.fft.rfft(pre, n)
    if global_whiten:
        ps = np.convolve(np.abs(S) ** 2, np.ones(101) / 101, mode="same")
        S2 = S / np.sqrt(ps + 1e-12 * ps.max() + 1e-30)
    else:
        S2 = S
    cc = np.abs(np.fft.irfft(S2 * np.conj(Pf), n)[: hi - lo + 1])
    return _peaks(cc, lo, ncand, 200)


def _peaks(c, lo, ncand, sep):
    c = c.copy(); out = []
    for _ in range(ncand):
        i = int(np.argmax(c))
        if c[i] <= 0:
            break
        out.append(lo + i)
        c[max(0, i - sep):i + sep] = 0
    return out


def _whiten_time(seg, fs):
    """Time-varying whitening of a time-domain segment (STFT weights 1/sqrt(smoothed power), band-limited), back to the time domain."""
    f, band = _band(fs)
    Y = _stft(seg)
    g = np.sqrt(_weights(Y)); g = g / (np.max(g, axis=1, keepdims=True) + 1e-30)
    Y2 = Y * g * band[None, :]
    return _istft(Y2, len(seg))


def _decimate(x, d):
    """FFT-domain decimation by integer d (input already band-limited well below fs/(2d))."""
    n = len(x) // d * d
    X = np.fft.rfft(x[:n]); m = n // d
    return np.fft.irfft(X[: m // 2 + 1], m) / d


def _cands_noncoherent(y, fs, key, sym_s, max_lag_s, expected_start, ncand=6, copies=1, d=4):
    """Candidate layout start lags from NON-coherent combination over ALL 116 symbols of every copy: sum_k rho_k(l + kL)^2, where rho_k is the
    energy-normalised cross-correlation of the (time-varying whitened, decimated) received signal with symbol k's unsigned burst. Data signs are unknown,
    so squares are used; this uses ~14x more symbols than the 8-symbol preamble."""
    L, total = layout_len(fs, sym_s)
    nsym = N_PRE + fec.coded_len(payload.NBITS)
    lo, hi = max(0, expected_start - int(max_lag_s * fs)), min(len(y) - total, expected_start + int(max_lag_s * fs))
    if hi < lo:
        return []
    end = min(len(y), hi + total * copies)
    z = _whiten_time(y[lo:end], fs)
    zd = _decimate(z, d)
    Ld = L // d
    nl = (hi - lo) // d + 1
    n = 1 << int(np.ceil(np.log2(len(zd) + Ld)))
    Zf = np.fft.rfft(zd, n)
    e = np.concatenate([[0.0], np.cumsum(zd ** 2)])
    En = np.sqrt(np.maximum(e[Ld:] - e[:-Ld], 1e-30))                  # window energy at each start index
    S = np.zeros(nl)
    for c in range(copies):
        for k in range(nsym):
            b = _burst(key, f"s{k}", L, fs)
            bd = _decimate(b, d)[:Ld]; bd = bd / (np.linalg.norm(bd) + 1e-30)
            cc = np.fft.irfft(Zf * np.conj(np.fft.rfft(bd, n)), n)
            off = (c * nsym + k) * Ld
            idx = np.arange(nl) + off
            ok = idx < len(En)
            r = np.zeros(nl); r[ok] = cc[idx[ok]] / En[idx[ok]]
            S += r ** 2
    return [lo + p * d for p in _peaks(S, 0, ncand, 3)]


MAX_LAG_S = 12.0     # start-lag search window around expected_start (EXP-044: 2.0 s missed layouts whose first copy was trimmed; 12 s recovers them at equal runtime and no extra false detections). EXP-034..043 used 2.0.


def symbol_stats(y, fs, key, beta=0.0, whiten=True, sym_s=0.09, max_lag_s=MAX_LAG_S, expected_start=0, ncand=6, decoy_keys=(), max_copies=4, min_pre=6.0, sync="noncoherent"):
    """Return (z, lag, sync_score) or, with decoy_keys, (z, lag, sync_score, [z_decoy...]) at the same lags. z (108,) are coded-symbol
    statistics (z>0 -> coded bit 1). sync = "preamble" (EXP-034: best coherent preamble peak), "coherent_m" (best 3 preamble peaks, chosen by
    the sum of z^2 over all 116 symbols) or "noncoherent" (default: plus candidates from the non-coherent all-symbol cross-correlation). The lag of the first copy is chosen among the cross-correlation peaks of the preamble by the STFT
    preamble statistic (sum of z over the 8 known +1 symbols). Further copies (embed(repeats=n)) are located at lag + c*total (+-48 samples,
    refined by the preamble statistic) and used only if their preamble sum is >= min_pre (null sd = sqrt(8) = 2.8); the copies are combined
    as sum(z_c)/sqrt(n), which keeps the null variance at 1 and gains 10 log10(n) dB for the signal."""
    y = y.astype(np.float64)
    L, total = layout_len(fs, sym_s)
    best = None
    n_max = int(max(1, min(max_copies, (len(y) - max(0, expected_start - int(max_lag_s * fs))) // total)))
    cands = list(_cands(y, fs, key, sym_s, max_lag_s, expected_start, ncand))
    nc_cands = []
    if sync == "noncoherent":
        for nc in sorted({1, n_max}):
            nc_cands += [r for l in _cands_noncoherent(y, fs, key, sym_s, max_lag_s, expected_start, 2, nc) for r in range(l - 4, l + 5, 2) if r >= 0]
    scored = []
    for lag in cands:
        zp = _stats_at(y, fs, key, lag, beta, whiten, sym_s, N_PRE, 0)
        if zp is not None:
            scored.append((float(np.sum(zp)), lag))
    scored.sort(reverse=True)
    if sync == "preamble":
        best = (scored[0][1], scored[0][0]) if scored else None
    else:
        # the full-layout statistic (sum of z^2 over the preamble and all data symbols) decides between the best few candidates
        pool = list(dict.fromkeys([l for _, l in scored[:3]] + nc_cands))
        for lag in pool:
            zall = _stats_at(y, fs, key, lag, beta, whiten, sym_s, N_PRE + fec.coded_len(payload.NBITS), 0)
            if zall is None:
                continue
            M = float(np.sum(zall ** 2))
            if best is None or M > best[1]:
                best = (lag, M)
    if best is None:
        return (None, None, None, []) if decoy_keys else (None, None, None)
    nd = fec.coded_len(payload.NBITS)
    keys = [key] + list(decoy_keys)
    lags = [best[0]]
    for c in range(1, max_copies):
        e = best[0] + c * total
        if e + total > len(y):
            break
        cand = max(range(e - 48, e + 49, 4), key=lambda l: float(np.sum(_stats_at(y, fs, key, l, beta, whiten, sym_s, N_PRE, 0))) if l >= 0 and l + total <= len(y) else -1e9)
        fine = max(range(cand - 3, cand + 4), key=lambda l: float(np.sum(_stats_at(y, fs, key, l, beta, whiten, sym_s, N_PRE, 0))) if l >= 0 and l + total <= len(y) else -1e9)
        if float(np.sum(_stats_at(y, fs, key, fine, beta, whiten, sym_s, N_PRE, 0))) < min_pre:
            break
        lags.append(fine)
    zsum = None
    for l in lags:
        zs = _stats_at(y, fs, keys, l, beta, whiten, sym_s, nd, N_PRE)
        zsum = [np.array(v) for v in zs] if zsum is None else [a + b for a, b in zip(zsum, zs)]
    zsum = [v / np.sqrt(len(lags)) for v in zsum]
    return (zsum[0], best[0], best[1], zsum[1:]) if decoy_keys else (zsum[0], best[0], best[1])


def null_z(y, fs, key, n=6, **kw):
    """Selection-matched null statistics: z vectors of n decoy keys, each with ITS OWN full synchronisation search (symbol_stats). The true-key z is
    taken at the lag that maximises a statistic over many candidate lags, which inflates its null rms (measured x1.10-1.29, mean 1.18, EXP-039,
    unmarked files); decoys evaluated at the true key's lag do NOT share that inflation and understate the null scale. Use these for sigma_null
    in closed-set tests and fusion weights. Costs about n times one decode."""
    out = []
    for i in range(n):
        z = symbol_stats(y, fs, f"{key}|nulldecoy{i}", **kw)[0]
        if z is not None:
            out.append(z)
    return out


def decode_z(z):
    bits = fec.decode_soft(-np.asarray(z))
    u = payload.unpack(bits)
    return bits, bool(u["crc_ok"] and u["version"] == payload.VERSION), int(u["content_id"])


def autotune_level(x, fs, bits, key, levels=None, panel=("aac64", "aac32", "mp3_64"), margin_db=4.0, repeats=1):
    """Closed-loop level search (EXP-040): embed at increasing levels (dB re local RMS), push each through the codec `panel` and decode with the
    v2 detector; L* is the lowest level at which EVERY panel codec yields the exact payload. Returns dict(level, found, suitable, margin_db, trace)
    with level = min(L* + margin_db, loudest grid level). If no grid level passes, the host is flagged UNSUITABLE (suitable False) and level is the
    loudest grid level. A lab protocol: it uses the same detector it is judged by and says nothing about audibility or any platform."""
    from . import audio_codecs, payload
    levels = sorted(float(v) for v in (levels if levels is not None else range(-64, -19, 4)))
    cid = payload.unpack(np.asarray(bits))["content_id"]
    trace = []
    for L in levels:
        y = embed(x, fs, bits, key, L, 0.0, repeats=repeats)
        ok_all = True
        for codec in panel:
            z, lag, _ = symbol_stats(audio_codecs.roundtrip(y, fs, codec), fs, key, 0.0, True, max_copies=max(repeats, 1))
            ok = False
            if z is not None:
                _, det, got = decode_z(z); ok = bool(det and got == cid)
            trace.append((L, codec, ok))
            if not ok:
                ok_all = False; break
        if ok_all:
            return {"level": float(min(L + margin_db, levels[-1])), "found": L, "suitable": True, "margin_db": margin_db, "trace": trace}
    return {"level": levels[-1], "found": None, "suitable": False, "margin_db": margin_db, "trace": trace}
