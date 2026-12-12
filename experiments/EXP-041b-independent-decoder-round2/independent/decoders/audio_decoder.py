"""Audio marker decoder (clean-room, from CLEAN_ROOM_SPEC.md).

1. decode to mono 48 kHz float
2. normalise by local RMS (50 ms, floor 0.1*global RMS)  -> marker ~ constant relative level
3. whiten long-term spectrum (apply 1/P(f) filter, P = smoothed Welch PSD of normalised signal)
4. cross-correlate with all 116 bursts (FFT) -> c_k(p)
5. lag scan: non-coherent energy excess summed over all (copy m, slot k) windows
   for every layout start tau in (-P, N) (P = 116 L) -> z-score E(tau)
6. at the best lag(s): per-copy energy test, combine marked copies coherently,
   z_k = sum c / (sigma sqrt(n)) for data slots 8..115, Viterbi, CRC16 + version==1.
"""
import sys, json, time
import numpy as np
sys.path.insert(0, "/tmp/indep2/decoders")
from common import *
from audio_io import load_audio

FS = 48000
L = int(round(0.09 * FS))
NSYM = 116
PER = NSYM * L


def local_rms_norm(x, fs=FS):
    N = len(x)
    W = int(0.05 * fs)
    cs = np.concatenate([[0.0], np.cumsum(x * x)])
    idx = np.arange(N)
    i0 = np.maximum(idx - W // 2, 0)
    i1 = np.minimum(idx + W // 2, N)
    lr = np.sqrt((cs[i1] - cs[i0]) / (i1 - i0))
    floor = 0.1 * np.sqrt(np.mean(x * x)) + 1e-6
    return x / np.maximum(lr, floor)


def whiten_filter(xn, nfft=4096, smooth=2):
    """Return Hsq(f) = 1/P(f) on the rfft grid of length nfft."""
    w = np.hanning(nfft)
    hop = nfft // 2
    P = np.zeros(nfft // 2 + 1)
    n = 0
    for i in range(0, len(xn) - nfft, hop):
        P += np.abs(np.fft.rfft(xn[i:i + nfft] * w)) ** 2
        n += 1
    P /= max(n, 1)
    if smooth > 0:
        k = np.ones(2 * smooth + 1) / (2 * smooth + 1)
        Pp = np.pad(P, smooth, mode="edge")
        P = np.convolve(Pp, k, mode="valid")
    f = np.fft.rfftfreq(nfft, 1.0 / FS)
    inband = (f >= 500) & (f <= 4000)
    P = np.maximum(P, 1e-6 * P[inband].max() + 1e-30)
    return 1.0 / P


def apply_filter(xn, Hsq, nfft=4096):
    """zero-phase filtering with 1/P (interpolated to the signal FFT grid)."""
    N = len(xn)
    M = 1 << int(np.ceil(np.log2(N + 2 * nfft)))
    fm = np.fft.rfftfreq(M, 1.0 / FS)
    fh = np.fft.rfftfreq(nfft, 1.0 / FS)
    H = np.interp(fm, fh, Hsq)
    X = np.fft.rfft(xn, M)
    y = np.fft.irfft(X * H, M)[:N]
    return y


def bandpass(y, lo=500.0, hi=4000.0):
    N = len(y)
    M = 1 << int(np.ceil(np.log2(N)))
    X = np.fft.rfft(y, M)
    f = np.fft.rfftfreq(M, 1.0 / FS)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, M)[:N]


def local_sigma(yb, win=48000):
    """local RMS of band-limited whitened signal, 1 s centred window."""
    N = len(yb)
    cs = np.concatenate([[0.0], np.cumsum(yb * yb)])
    idx = np.arange(N)
    i0 = np.maximum(idx - win // 2, 0)
    i1 = np.minimum(idx + win // 2, N)
    return np.sqrt((cs[i1] - cs[i0]) / (i1 - i0) + 1e-30)


def box_smooth(A, tw, fw):
    """uniform (2tw+1)x(2fw+1) moving average of A (T,F), edge-clipped normalisation."""
    def _ma(A, r, axis):
        if r == 0:
            return A
        n = A.shape[axis]
        cs = np.cumsum(A, axis=axis)
        zero = np.zeros_like(np.take(cs, [0], axis=axis))
        cs = np.concatenate([zero, cs], axis=axis)
        idx = np.arange(n)
        i0 = np.maximum(idx - r, 0)
        i1 = np.minimum(idx + r + 1, n)
        up = np.take(cs, i1, axis=axis) - np.take(cs, i0, axis=axis)
        cnt = (i1 - i0).astype(float)
        shape = [1] * A.ndim
        shape[axis] = n
        return up / cnt.reshape(shape)
    return _ma(_ma(A, tw, 0), fw, 1)


def local_whiten(x, nfft=2048, hop=512, tw=12, fw=3):
    """STFT-domain local whitening: divide each bin by sqrt of locally smoothed |X|^2.
    Returns time signal with ~unit PSD noise (up to a constant)."""
    N = len(x)
    w = np.hanning(nfft + 1)[:-1]
    pad = nfft
    xp = np.concatenate([np.zeros(pad), x, np.zeros(pad + nfft)])
    nfr = (len(xp) - nfft) // hop + 1
    idx = np.arange(nfft)[None, :] + hop * np.arange(nfr)[:, None]
    X = np.fft.rfft(xp[idx] * w[None, :], axis=1)
    P = np.abs(X) ** 2
    Ps = box_smooth(P, tw, fw)
    floor = 1e-8 * Ps.mean() + 1e-30
    G = 1.0 / np.sqrt(Ps + floor)
    fr = np.fft.irfft(X * G, nfft, axis=1)
    out = np.zeros(len(xp))
    for t in range(nfr):
        out[t * hop:t * hop + nfft] += fr[t]
    out /= (w.sum() / hop)    # sum of Hann windows at this hop
    return out[pad:pad + N]


class AudioScan:
    def __init__(self, x, key, mode="local", local_norm=True, clip=6.0, tw=1, fw=1, nfft=2048, hop=512):
        self.key = key
        self.N = len(x)
        self.clip = clip
        xn = local_rms_norm(x) if local_norm else x.copy()
        if mode == "local":
            y = local_whiten(xn, nfft=nfft, hop=hop, tw=tw, fw=fw)
        elif mode == "global":
            y = apply_filter(xn, whiten_filter(xn))
        else:
            y = xn
        N = self.N
        Mf = 1 << int(np.ceil(np.log2(N + L)))
        Y = np.fft.rfft(y, Mf)
        npos = N - L + 1
        self.c = np.zeros((NSYM, npos), dtype=np.float32)
        for k in range(NSYM):
            b = burst(key, k, L, FS)
            B = np.fft.rfft(b, Mf)
            cc = np.fft.irfft(Y * np.conj(B), Mf)[:npos]
            self.c[k] = cc.astype(np.float32)
        # robust global noise scale (same for every slot: bursts are statistically identical)
        sub = self.c[:, ::97].astype(np.float64)
        self.sigma = 1.4826 * np.median(np.abs(sub))
        self.c /= self.sigma
        self.npos = npos
        zz = np.random.default_rng(1).standard_normal(400000)
        self.clipmean = float(np.mean(np.minimum(zz ** 2, self.clip ** 2)))

    # ------------------------------------------------------------ lag scan
    def lag_scan(self, copies=(0, 1, 2, 3)):
        """E(tau) z-score of summed energy excess; tau in [-(P-L)..npos-1]."""
        npos = self.npos
        # E[min(z^2,clip^2)] for z~N(0,1)
        zz = np.random.default_rng(1).standard_normal(400000)
        self.clipmean = float(np.mean(np.minimum(zz ** 2, self.clip ** 2)))
        lo = -(PER - L)                 # tau range lower bound
        T = npos - lo
        acc = np.zeros(T)
        cnt = np.zeros(T)
        for k in range(NSYM):
            e = np.minimum(self.c[k].astype(np.float64) ** 2, self.clip ** 2) - self.clipmean
            for m in copies:
                # position p = tau + m*P + k*L  -> tau = p - m*P - k*L
                off = m * PER + k * L
                # tau index = tau - lo = p - off - lo
                s = -off - lo
                # p ranges 0..npos-1 -> idx s..s+npos-1 (clip to [0,T))
                a0 = max(s, 0); a1 = min(s + npos, T)
                if a1 <= a0:
                    continue
                acc[a0:a1] += e[a0 - s:a1 - s]
                cnt[a0:a1] += 1
        with np.errstate(invalid="ignore", divide="ignore"):
            E = acc / np.sqrt(2 * np.maximum(cnt, 1))
        E[cnt < 20] = -1e9
        self.lo = lo
        self.cnt = cnt
        return E, lo

    def slot_values(self, tau, m):
        """c_k at tau+mP+kL for all 116 slots; NaN where outside file."""
        out = np.full(NSYM, np.nan)
        for k in range(NSYM):
            p = tau + m * PER + k * L
            if 0 <= p < self.npos:
                out[k] = self.c[k, p]
        return out


def refine_tau(scan, tau0, rad=12, copies=(-1, 0, 1, 2, 3)):
    best = None
    for t in range(tau0 - rad, tau0 + rad + 1):
        s = 0.0; n = 0
        for m in copies:
            v = scan.slot_values(t, m)
            ok = ~np.isnan(v)
            s += np.sum(np.minimum(v[ok] ** 2, scan.clip ** 2) - scan.clipmean); n += ok.sum()
        if n == 0:
            continue
        sc = s / np.sqrt(2 * n)
        if best is None or sc > best[0]:
            best = (sc, t)
    return best[1]


def decode_at(scan, tau, copy_sets):
    """Return list of (copy_set, valid, cid, z) for each copy-set hypothesis."""
    res = []
    for cs in copy_sets:
        zs = np.zeros(NSYM); ns = np.zeros(NSYM)
        for m in cs:
            v = scan.slot_values(tau, m)
            ok = ~np.isnan(v)
            zs[ok] += v[ok]; ns[ok] += 1
        z = np.where(ns > 0, zs / np.sqrt(np.maximum(ns, 1)), 0.0)
        zd = z[8:]
        ok_, ver, cid, bits = decode_symbols(zd)
        res.append((cs, ok_, ver, cid, z))
    return res
