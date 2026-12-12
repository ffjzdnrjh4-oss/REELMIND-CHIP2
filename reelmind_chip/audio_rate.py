"""Audio marker v2: time-scale (rate) tolerant synchronisation (lab prototype; optional fallback, off by default).

Problem (exploration audio_tempo): the v2 detector uses ONE lag for the whole 10.44 s layout, so a time-scale error eps of the received audio
moves the last symbol by eps * 501 120 samples; coherent correlation over the 0.5-4 kHz burst needs the lag right to about 0.25 ms (12 samples),
so only |eps| <~ 2e-5 decodes. This module searches (lag, eps) jointly:

 stage 1  per-symbol normalised cross-correlation curves r_k(l) of the whitened, decimated received signal with every symbol's unsigned burst
          (as in audio_v2._cands_noncoherent), then, for each eps on a grid, S(l) = sum_k r_k(l + k*Ld*(1+eps))^2. The per-symbol curves are computed
          once; each hypothesis is 116 contiguous slice-adds, so the grid is cheap. Valid while the burst itself is not distorted by the time scale
          (eps * 4320 samples <~ 7 samples, i.e. |eps| <~ 1.5e-3).
 stage 2  the best few (eps, l) peaks are refined: the received signal is resampled to the nominal time line, y_eps[n] = y[n (1 + eps)] (cubic),
          the lag is refined over a few samples, and the candidate with the largest full-layout statistic sum z^2 is decoded by the ordinary stats.

Selection-matched null: decoy keys run the SAME search, so closed-set acceptance compares like with like. Blind acceptance (CRC-16 + version) is
applied after a search over about 2 * eps_max / step hypotheses; its multiplicity must be read from the experiment report, not assumed.
Not a platform claim; says nothing about how a platform retimes audio (H3)."""
import numpy as np
from . import fec, payload
from .audio_marker import _burst, layout_len, N_PRE
from . import audio_v2 as a2

EPS_MAX = 1.5e-3
EPS_STEP = 3e-5


def resample_rate(y, eps):
    """y_eps[n] = y[n * (1 + eps)] with 4-point cubic (Catmull-Rom) interpolation; undoes a time stretch of the received audio by (1 + eps)."""
    n = int((len(y) - 3) / (1.0 + eps))
    t = np.arange(n) * (1.0 + eps)
    i = np.floor(t).astype(np.int64); u = t - i
    i = np.clip(i, 1, len(y) - 3)
    p0, p1, p2, p3 = y[i - 1], y[i], y[i + 1], y[i + 2]
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def _curves(y, fs, key, sym_s, lo, span, d=4):
    """Returns (R, Ld, nsym): R[k, i] = rho_k(i)^2 for symbol k, with i the decimated start index relative to `lo`; Ld = symbol length in decimated samples."""
    L, total = layout_len(fs, sym_s)
    nsym = N_PRE + fec.coded_len(payload.NBITS)
    seg = y[lo:lo + span]
    z = a2._whiten_time(seg, fs)
    zd = a2._decimate(z, d)
    Ld = L // d
    n = 1 << int(np.ceil(np.log2(len(zd) + Ld)))
    Zf = np.fft.rfft(zd, n)
    e = np.concatenate([[0.0], np.cumsum(zd ** 2)])
    En = np.sqrt(np.maximum(e[Ld:] - e[:-Ld], 1e-30))
    R = np.zeros((nsym, len(En)), dtype=np.float32)
    for k in range(nsym):
        b = _burst(key, f"s{k}", L, fs)
        bd = a2._decimate(b, d)[:Ld]; bd = bd / (np.linalg.norm(bd) + 1e-30)
        cc = np.fft.irfft(Zf * np.conj(np.fft.rfft(bd, n)), n)[: len(En)]
        R[k] = (cc / En) ** 2
    return R, Ld, nsym


def scan(y, fs, key, sym_s=0.09, max_lag_s=2.0, expected_start=0, eps_max=EPS_MAX, step=EPS_STEP, ntop=3, d=None):
    """Stage 1. Returns a list of (score, eps, lag_samples) for the best distinct peaks. d = decimation (default: effective rate of about 12 kHz)."""
    L0 = layout_len(fs, sym_s)[0]
    d = d or max(q for q in range(1, max(1, int(fs // 12000)) + 1) if L0 % q == 0)        # effective rate of about 12 kHz; d must divide the symbol length
    L, total = layout_len(fs, sym_s)
    lo = max(0, expected_start - int(max_lag_s * fs))
    hi = min(len(y) - int(total * (1 + eps_max)) - 2 * L, expected_start + int(max_lag_s * fs))          # the (possibly stretched) layout must fit inside y
    if hi < lo:
        return []
    span = (hi - lo) + int(total * (1 + eps_max)) + 2 * L
    R, Ld, nsym = _curves(y, fs, key, sym_s, lo, span, d)
    nl = (hi - lo) // d + 1
    eps_grid = np.arange(-eps_max, eps_max + 1e-12, step)
    best = []
    for eps in eps_grid:
        S = np.zeros(nl, dtype=np.float32)
        ok = True
        for k in range(nsym):
            off = int(round(k * Ld * (1.0 + eps)))
            if off + nl > R.shape[1]:
                ok = False; break
            S += R[k, off:off + nl]
        if not ok:
            continue
        for _ in range(2):
            i = int(np.argmax(S)); best.append((float(S[i]), float(eps), lo + i * d)); S[max(0, i - 3):i + 4] = 0
    best.sort(reverse=True)
    out = []
    for sc, eps, lag in best:
        if all(abs(lag - l2) > 40 or abs(eps - e2) > 2 * step for _, e2, l2 in out):
            out.append((sc, eps, lag))
        if len(out) >= ntop:
            break
    return out


_REF = {}


def _ref(key, fs, sym_s, nsyms):
    """Band-limited reference STFT of the unsigned burst layout (cached: it is identical for every hypothesis)."""
    k = (key, fs, sym_s, nsyms)
    if k not in _REF:
        if len(_REF) > 16:
            _REF.clear()
        f, band = a2._band(fs)
        _REF[k] = a2._stft(a2._unsigned_bursts(key, fs, sym_s, 0, nsyms))[:, band]
    return _REF[k]


def _z_at(y, fs, key, lag, sym_s, first, count):
    """Same statistic as audio_v2._stats_at (whitened STFT matched filter, no shaping) with a cached reference. Returns z for symbols first..first+count-1."""
    L, total = layout_len(fs, sym_s)
    f, band = a2._band(fs)
    seg = y[lag:lag + total]
    if lag < 0 or len(seg) < total:
        return None
    Y = a2._stft(seg)
    Wt = a2._weights(Y)
    nsyms = N_PRE + fec.coded_len(payload.NBITS)
    Rb = _ref(key, fs, sym_s, nsyms)
    nf = min(Y.shape[0], Rb.shape[0])
    Yb, Wb = Y[:nf][:, band], Wt[:nf][:, band]
    num_f = np.real(np.sum(Wb * np.conj(Rb[:nf]) * Yb, axis=1))
    den_f = np.sum(Wb * np.abs(Rb[:nf]) ** 2, axis=1)
    z = np.zeros(count)
    for j in range(count):
        k = first + j
        i0 = int(np.ceil(k * L / a2.HOP)); i1 = int(np.floor(((k + 1) * L - a2.NFFT) / a2.HOP))
        if i1 < i0 or i1 >= nf:
            continue
        sl = slice(i0, i1 + 1)
        z[j] = num_f[sl].sum() / (np.sqrt(den_f[sl].sum()) + 1e-30)
    return z


def symbol_stats_rate(y, fs, key, sym_s=0.09, max_lag_s=2.0, expected_start=0, eps_max=EPS_MAX, step=EPS_STEP, ntop=3, decoy_keys=(), fine_step=1e-5, fine_n=3):
    """Like audio_v2.symbol_stats (one copy, whitened, no spectral shaping) but with a time-scale search.
    Returns (z, lag, eps, score) or, with decoy_keys, (z, lag, eps, score, [z_decoy...]); each decoy key runs the same search (selection-matched null).
    lag is the layout start in the RESAMPLED (nominal-time) signal; eps is the stretch that was undone (y_eps[n] = y[n (1 + eps)])."""
    y = y.astype(np.float64)
    L, total = layout_len(fs, sym_s)
    nsym = N_PRE + fec.coded_len(payload.NBITS); nd = fec.coded_len(payload.NBITS)
    cands = scan(y, fs, key, sym_s, max_lag_s, expected_start, eps_max, step, ntop)

    def M_at(ye, l):
        zz = _z_at(ye, fs, key, l, sym_s, 0, nsym)
        return -1.0 if zz is None else float(np.sum(zz ** 2))

    best = None
    for sc, eps0, lag0 in cands:
        cb = None
        for dj in range(-fine_n, fine_n + 1):                     # stage 2a: time scale on a fine grid, lag on a coarse trio (peak half-width ~6 samples)
            eps = eps0 + dj * fine_step
            ye = resample_rate(y, eps)
            l0 = int(round(lag0 / (1.0 + eps)))
            for l in (l0 - 4, l0, l0 + 4):
                M = M_at(ye, l)
                if cb is None or M > cb[0]:
                    cb = (M, l, eps, ye)
        M, l, eps, ye = cb                                       # stage 2b: lag to the sample, then one more time-scale step each way at that lag
        M, l = max((M_at(ye, q), q) for q in range(l - 3, l + 4))
        for de in (-fine_step, fine_step):
            y2 = resample_rate(y, eps + de)
            l2 = int(round(l * (1.0 + eps) / (1.0 + eps + de)))
            for q in (l2 - 1, l2, l2 + 1):
                m2 = M_at(y2, q)
                if m2 > M:
                    M, l, eps, ye = m2, q, eps + de, y2
        if best is None or M > best[0]:
            best = (M, l, eps, ye)
    if best is None:
        return (None, None, None, None, []) if decoy_keys else (None, None, None, None)
    M, fine, eps, ye = best
    z = _z_at(ye, fs, key, fine, sym_s, N_PRE, nd)
    if decoy_keys:
        zd = []
        for dk in decoy_keys:
            r = symbol_stats_rate(y, fs, dk, sym_s, max_lag_s, expected_start, eps_max, step, ntop, (), fine_step, fine_n)
            if r[0] is not None:
                zd.append(r[0])
        return z, fine, eps, M, zd
    return z, fine, eps, M
