"""Objective visibility / audibility PROXIES for watermark residuals. None of these is a human test and none is validated against one
in this project: they rank configurations, they do not establish imperceptibility. Video: PSNR_Y, local-SSIM statistics (mean and worst
region), a Watson-style DCT-domain JND model, and a temporal-fluctuation measure of the residual. Audio: a Johnston-style
masking-threshold noise-to-mask ratio and A-weighted SNR. Pure numpy.

Watson-style model: the 8x8 sensitivity table below is Watson's DCT threshold table as reproduced in Cox, Miller, Bloom,
'Digital Watermarking' (typed from memory of that table; treat absolute JND numbers as approximate, relative comparisons as meaningful).
Luminance masking exponent 0.649, contrast masking exponent 0.7, Minkowski pooling beta = 4."""
import numpy as np
from . import dct, video_io

WATSON_T = np.array([
    [1.40, 1.01, 1.16, 1.66, 2.40, 3.43, 4.79, 6.56],
    [1.01, 1.45, 1.32, 1.52, 2.00, 2.71, 3.67, 4.93],
    [1.16, 1.32, 2.24, 2.59, 2.98, 3.64, 4.60, 5.88],
    [1.66, 1.52, 2.59, 3.77, 4.55, 5.30, 6.28, 7.60],
    [2.40, 2.00, 2.98, 4.55, 6.15, 7.46, 8.71, 10.17],
    [3.43, 2.71, 3.64, 5.30, 7.46, 9.62, 11.58, 13.51],
    [4.79, 3.67, 4.60, 6.28, 8.71, 11.58, 14.50, 17.29],
    [6.56, 4.93, 5.88, 7.60, 10.17, 13.51, 17.29, 21.15]])


def psnr_y(a, b):
    mse = np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2)
    return float("inf") if mse == 0 else float(10 * np.log10(255.0 ** 2 / mse))


def _box(x, k):
    c = np.cumsum(np.cumsum(np.pad(x, ((1, 0), (1, 0))), 0), 1)
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


def ssim_map(a, b, k=7):
    a, b = a.astype(np.float64), b.astype(np.float64)
    C1, C2 = (0.01 * 255) ** 2, (0.03 * 255) ** 2
    ma, mb = _box(a, k), _box(b, k)
    va, vb, cab = _box(a * a, k) - ma * ma, _box(b * b, k) - mb * mb, _box(a * b, k) - ma * mb
    return ((2 * ma * mb + C1) * (2 * cab + C2)) / ((ma * ma + mb * mb + C1) * (va + vb + C2))


def watson_mask(coefs):
    """Watson masking threshold (DCT-amplitude units) for every coefficient of every 8x8 block of a HOST (or received) plane.
    coefs: (nby, nbx, 8, 8) orthonormal DCT. Luminance masking from the block DC, contrast masking from the coefficient itself."""
    c = coefs.astype(np.float64)
    dc = np.maximum(c[:, :, 0, 0], 1.0)
    tl = WATSON_T[None, None] * ((dc / 1024.0) ** 0.649)[:, :, None, None]
    return np.maximum(tl, (np.abs(c) ** 0.7) * tl ** 0.3)


def watson_blocks(ref, test):
    """Per-block Watson-style distortion (Minkowski-4 pool of |dC|/mask over the 64 coefficients) and the fraction of coefficients with
    |dC|/mask > 1 (supra-threshold). Returns (D[nby,nbx], frac_supra[nby,nbx])."""
    h, w = ref.shape[0] // 8 * 8, ref.shape[1] // 8 * 8
    cr = dct.dct_blocks(dct.to_blocks(ref.astype(np.float32), h, w)).astype(np.float64)
    ct = dct.dct_blocks(dct.to_blocks(test.astype(np.float32), h, w)).astype(np.float64)
    mask = watson_mask(cr)
    r = np.abs(ct - cr) / mask
    return (np.sum(r ** 4, axis=(2, 3))) ** 0.25, np.mean(r > 1.0, axis=(2, 3))


def video_visibility(ref_path, test_path, step=4, max_frames=40):
    """Compare two equal-size videos (same frame count) on every `step`-th frame. Returns a dict of proxies (lower = less visible, except psnr/ssim)."""
    ps, sm, sw, d95, fr, dm, resid = [], [], [], [], [], [], []
    gr, gt = video_io.read_frames(ref_path), video_io.read_frames(test_path)
    for i, ((yr, _, _), (yt, _, _)) in enumerate(zip(gr, gt)):
        if i % step or len(ps) >= max_frames:
            continue
        ps.append(psnr_y(yr, yt))
        m = ssim_map(yr, yt)
        sm.append(float(m.mean())); sw.append(float(np.percentile(m, 5)))
        D, F = watson_blocks(yr, yt)
        d95.append(float(np.percentile(D, 95))); dm.append(float(D.mean())); fr.append(float(F.mean()))
        resid.append(yt.astype(np.float32) - yr.astype(np.float32))
    R = np.stack(resid)
    return {"psnr_y": float(np.mean(ps)), "ssim_mean": float(np.mean(sm)), "ssim_p5": float(np.mean(sw)), "watson_D_mean": float(np.mean(dm)),
            "watson_D_p95": float(np.mean(d95)), "supra_frac": float(np.mean(fr)),
            "resid_rms": float(np.sqrt(np.mean(R ** 2))), "temporal_fluct": float(np.mean(np.std(R, axis=0))), "frames_scored": len(ps)}


# ---------------------------------------------------------------- audio
def _bark(f):
    return 13 * np.arctan(0.00076 * f) + 3.5 * np.arctan((f / 7500.0) ** 2)


def _ath_db(f):
    f = np.maximum(f, 20.0) / 1000.0
    return 3.64 * f ** -0.8 - 6.5 * np.exp(-0.6 * (f - 3.3) ** 2) + 1e-3 * f ** 4


def _a_weight_db(f):
    f2 = np.maximum(f, 1.0) ** 2
    ra = (12194.0 ** 2 * f2 ** 2) / ((f2 + 20.6 ** 2) * np.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2)) * (f2 + 12194.0 ** 2))
    return 20 * np.log10(ra + 1e-12) + 2.0


def masking_threshold_bins(Xh_power, f, n_fft=None, play_level_db=96.0):
    """Per-FFT-bin masking threshold (mean-square power units of |X_k|^2 * 2/sum(win)^2) of one host frame, Johnston-style (see audio_audibility).
    Xh_power: |X_k|^2 of the windowed host frame (rfft bins), f: bin frequencies. Returns (thr_bins, norm-free)."""
    z = _bark(f); nb = int(np.ceil(z.max())) + 1; band = np.minimum(z.astype(int), nb - 1); zc = np.arange(nb) + 0.5
    dz = zc[None, :] - zc[:, None]
    spread = 10 ** ((15.81 + 7.5 * (dz + 0.474) - 17.5 * np.sqrt(1 + (dz + 0.474) ** 2)) / 10)
    eh = np.bincount(band, weights=Xh_power, minlength=nb)
    sfm_db = 10 * np.log10(np.exp(np.mean(np.log(Xh_power + 1e-20))) / (np.mean(Xh_power) + 1e-20) + 1e-20)
    alpha = min(sfm_db / -60.0, 1.0)
    off = alpha * (14.5 + zc) + (1 - alpha) * 5.5
    thr_b = (spread @ eh) * 10 ** (-off / 10)
    cnt = np.maximum(np.bincount(band, minlength=nb), 1)
    return (thr_b / cnt)[band]


def audio_audibility(host, marked, fs, n_fft=2048, play_level_db=96.0):
    """Noise-to-mask analysis of the added watermark w = marked - host (mono float arrays in [-1,1]-ish). The masking threshold of the host
    per frame/bark band follows Johnston (1988): Schroeder spreading, tonality from spectral flatness, offset -(14.5+z) dB tonal / -5.5 dB
    noise-like, floor = absolute threshold in quiet with full scale assumed at `play_level_db` dB SPL. Returns fraction of
    (frame, critical-band) cells where the watermark exceeds the threshold, the 95th-percentile NMR [dB], and A-weighted SNR [dB]."""
    host = host.astype(np.float64); w = marked.astype(np.float64)[: len(host)] - host[: len(marked)]
    host = host[: len(w)]
    hop = n_fft // 2
    win = np.hanning(n_fft)
    n = (len(host) - n_fft) // hop + 1
    if n < 1:
        raise ValueError("audio too short")
    f = np.fft.rfftfreq(n_fft, 1.0 / fs)
    z = _bark(f)
    nb = int(np.ceil(z.max())) + 1
    band = np.minimum(z.astype(int), nb - 1)
    zc = np.arange(nb) + 0.5
    dz = zc[None, :] - zc[:, None]                                       # spreading from masker band i to maskee band j
    spread_db = 15.81 + 7.5 * (dz + 0.474) - 17.5 * np.sqrt(1 + (dz + 0.474) ** 2)
    spread = 10 ** (spread_db / 10)
    norm = 2.0 / (np.sum(win) ** 2)                                      # |X_k|^2 * norm = mean-square power (a sine of amplitude A gives A^2/2)
    ath_lin = 10 ** ((_ath_db(f) - play_level_db) / 10) * 0.5            # absolute threshold in the same mean-square units (full-scale sine = play_level_db)
    ath_b = np.bincount(band, weights=ath_lin, minlength=nb) / np.maximum(np.bincount(band, minlength=nb), 1)
    cells_above, nmr = 0, []
    tot_cells = 0
    for t in range(n):
        s = slice(t * hop, t * hop + n_fft)
        Xh = np.abs(np.fft.rfft(host[s] * win)) ** 2
        Xw = np.abs(np.fft.rfft(w[s] * win)) ** 2
        eh = np.bincount(band, weights=Xh * norm, minlength=nb)
        ew = np.bincount(band, weights=Xw * norm, minlength=nb)
        if eh.sum() <= 1e-18:
            continue
        sfm_db = 10 * np.log10(np.exp(np.mean(np.log(Xh + 1e-20))) / (np.mean(Xh) + 1e-20) + 1e-20)
        alpha = min(sfm_db / -60.0, 1.0)
        off = alpha * (14.5 + zc) + (1 - alpha) * 5.5
        thr = (spread @ eh) * 10 ** (-off / 10)
        thr = np.maximum(thr, ath_b * np.bincount(band, minlength=nb))      # band-summed absolute threshold
        used = (ew > 0) & (zc < 22)
        r = 10 * np.log10((ew[used] + 1e-30) / (thr[used] + 1e-30))
        nmr.extend(r.tolist()); cells_above += int(np.sum(r > 0)); tot_cells += int(used.sum())
    Aw = 10 ** (_a_weight_db(np.fft.rfftfreq(len(host), 1.0 / fs)) / 20)
    Hs, Ws = np.fft.rfft(host) * Aw, np.fft.rfft(w) * Aw
    snr_a = 10 * np.log10(np.sum(np.abs(Hs) ** 2) / max(np.sum(np.abs(Ws) ** 2), 1e-30))
    nmr = np.array(nmr)
    return {"frac_above_mask": cells_above / max(tot_cells, 1), "nmr_p95_db": float(np.percentile(nmr, 95)), "nmr_median_db": float(np.median(nmr)),
            "snr_a_db": float(snr_a)}
