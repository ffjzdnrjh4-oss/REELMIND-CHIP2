"""Geometric synchronisation for the video marker: a key-derived constellation of K weak sinusoidal PILOTS (a 'reference signal') is added to the
luma; a blind detector finds their spatial-frequency peaks in the temporal-mean frame, matches the received constellation to the known one by a
RANSAC-like search over 2-pilot/2-peak hypotheses (so rotation, anisotropic scale, MIRROR and 180-degree flips all fall out of one general 2x2
frequency-domain matrix B), refines B and the pilots' complex amplitudes by direct DTFT evaluation, recovers the translation from the pilot
phases, and finally resamples every received frame back onto the canonical canvas, where the ordinary block-DCT decoder runs.
Model: received coordinate x' = A x + t (x canonical, x' received, pixel units), pilot frequencies transform as g = B f with B = A^{-T}.
Everything is numpy. This is a lab prototype; no claim about any platform's processing."""
import functools
import hashlib
from dataclasses import dataclass
import numpy as np


def _rng(key, tag):
    return np.random.default_rng(int.from_bytes(hashlib.sha256(f"{key}|pilot1|{tag}".encode()).digest()[:8], "little"))


def pilot_constellation(key, K=8, rmin=0.075, rmax=0.26, min_sep=0.03, axis_guard_deg=8.0):
    """K pilot frequencies f_k (cycles/pixel, (fx, fy)), phases phi_k. Frequencies avoid the axes (+-axis_guard_deg, where border leakage lies)
    and the codec-grid harmonics k/16 (+-0.006), and are pairwise separated by at least min_sep."""
    rng = _rng(key, "const")
    f, tries = [], 0
    while len(f) < K and tries < 100000:
        tries += 1
        r = rng.uniform(rmin, rmax)
        th = rng.uniform(0.0, np.pi)                              # half plane: f and -f are the same real pilot
        ang = np.degrees(th) % 90.0
        if min(ang, 90.0 - ang) < axis_guard_deg:
            continue
        c = np.array([r * np.cos(th), r * np.sin(th)])
        if any(abs(c[i] * 16 - round(c[i] * 16)) < 0.1 for i in (0, 1)):
            continue
        if any(np.linalg.norm(c - q) < min_sep for q in f) or any(np.linalg.norm(c + q) < min_sep for q in f):
            continue
        f.append(c)
    return np.array(f), rng.uniform(0, 2 * np.pi, K)


def pilot_image(shape, key, amp, K=8, band=(0.075, 0.26)):
    """Sum of K cosines of amplitude `amp` (luma levels, before any gate); shape = (h, w).
    The image does not depend on the frame, only on (shape, key, amp, K, band), so it is computed once and reused for every frame of a clip
    (speed-up only; the values are bit-identical to the uncached computation). The returned array is READ-ONLY: copy before modifying."""
    return _pilot_image_cached((int(shape[0]), int(shape[1])), str(key), float(amp), int(K), (float(band[0]), float(band[1])))


@functools.lru_cache(maxsize=4)
def _pilot_image_cached(shape, key, amp, K, band):
    h, w = shape
    f, phi = pilot_constellation(key, K, band[0], band[1])
    x = np.arange(w, dtype=np.float64); y = np.arange(h, dtype=np.float64)
    out = np.zeros((h, w), dtype=np.float64)
    for (fx, fy), ph in zip(f, phi):
        out += np.cos(2 * np.pi * fy * y[:, None] + 2 * np.pi * fx * x[None, :] + ph)
    img = (amp * out).astype(np.float32)
    img.setflags(write=False)
    return img


def activity_gate(y, floor=0.15, win=16, ref=6.0, cap=2.0):
    """Smooth gate from local luma std (embedder side), the same idea as the payload's block gain: textured areas (std >= ref) carry the pilot
    at up to `cap` x its nominal amplitude, quiet areas at `floor` x."""
    yf = y.astype(np.float32)
    h, w = yf.shape
    k = win
    c1 = np.cumsum(np.cumsum(np.pad(yf, ((1, 0), (1, 0))), 0), 1)
    c2 = np.cumsum(np.cumsum(np.pad(yf * yf, ((1, 0), (1, 0))), 0), 1)
    def box(c):
        return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)
    m, m2 = box(c1), box(c2)
    sd = np.sqrt(np.maximum(m2 - m * m, 0.0))
    g = np.clip(sd / ref, floor, cap)
    g = np.pad(g, ((k // 2, h - g.shape[0] - k // 2), (k // 2, w - g.shape[1] - k // 2)), mode="edge")
    return g


def embed_pilots(y_marked_float, y_host, key, amp, K=8, floor=0.15, cap=2.0, band=(0.075, 0.26)):
    """Add the gated pilot image to a float luma plane (already carrying the payload); returns float32 (caller rounds/clips)."""
    g = activity_gate(y_host, floor, cap=cap) if floor < 1.0 or cap > 1.0 else 1.0
    return y_marked_float + pilot_image(y_host.shape, key, amp, K, band) * g


# ----------------------------------------------------------------------------- detection
def mean_frame(frames):
    acc, n = None, 0
    for y in frames:
        acc = y.astype(np.float64) if acc is None else acc + y
        n += 1
    return (acc / max(n, 1)).astype(np.float32), n


def _highpass(m, k=7):
    c = np.cumsum(np.cumsum(np.pad(m.astype(np.float64), ((1, 0), (1, 0))), 0), 1)
    box = (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)
    h, w = m.shape
    b = np.pad(box, ((k // 2, h - box.shape[0] - k // 2), (k // 2, w - box.shape[1] - k // 2)), mode="edge")
    return (m - b).astype(np.float32)


def dtft(m, g):
    """Direct DTFT of real image m at spatial frequency g=(gx, gy) in cycles/pixel: sum m[y,x] exp(-2 pi i (gx x + gy y))."""
    h, w = m.shape
    x = np.arange(w); y = np.arange(h)
    ax = 2 * np.pi * g[0] * x; ay = 2 * np.pi * g[1] * y
    mr = m @ np.cos(ax).astype(np.float32); mi = -(m @ np.sin(ax).astype(np.float32))
    row = mr.astype(np.float64) + 1j * mi.astype(np.float64)
    return complex(np.sum(row * np.exp(-1j * ay)))


def _spectrum_snr(mhp, box=31):
    """Windowed FFT of the highpassed mean frame, its power spectrum P and the local-contrast map P / (local mean of P over a box x box neighbourhood)."""
    h, w = mhp.shape
    win = np.outer(np.hanning(h), np.hanning(w)).astype(np.float32)
    F = np.fft.fft2(mhp * win)
    P = np.abs(F) ** 2
    k = box                                                                   # local mean of |F|^2 by cumulative sums on the wrapped spectrum
    Pw = np.pad(P.astype(np.float64), k // 2, mode="wrap")                    # float64: a float32 running sum loses the small high-frequency bins next to the huge
    cs = np.cumsum(np.cumsum(np.pad(Pw, ((1, 0), (1, 0))), 0), 1)             # low-frequency ones and the box mean came out negative on smooth frames
    loc = (cs[k:, k:] - cs[:-k, k:] - cs[k:, :-k] + cs[:-k, :-k]) / (k * k)
    loc = np.maximum(loc[:h, :w], 0.0)
    return F, P / (loc + 1e-12)


def find_peaks(mhp, n_peaks=48, fmin=0.04, fmax=0.47, nms=3, box=31):
    """Candidate spectral peaks (positive half-plane): returns (M,2) frequencies (cycles/px), their local SNR (|F|^2 / local mean |F|^2)."""
    h, w = mhp.shape
    F, snr = _spectrum_snr(mhp, box)
    ky = np.fft.fftfreq(h)[:, None]; kx = np.fft.fftfreq(w)[None, :]
    half = (ky > 0) | ((ky == 0) & (kx > 0))
    rad = np.sqrt(kx ** 2 + ky ** 2)
    valid = half & (rad >= fmin) & (rad <= fmax)
    snr = np.where(valid, snr, 0.0)
    pad = np.pad(snr, nms, mode="constant")
    mx = np.zeros_like(snr, dtype=bool)
    ismax = np.ones_like(snr, dtype=bool)
    for dy in range(-nms, nms + 1):
        for dx in range(-nms, nms + 1):
            if dy or dx:
                ismax &= snr >= pad[nms + dy:nms + dy + h, nms + dx:nms + dx + w]
    idx = np.argwhere(ismax & (snr > 8.0))
    order = np.argsort(-snr[idx[:, 0], idx[:, 1]])[:n_peaks]
    idx = idx[order]
    out = np.stack([kx[0, idx[:, 1]], ky[idx[:, 0], 0]], axis=1)
    return out, snr[idx[:, 0], idx[:, 1]], F


def _lsq_B(f, g, s):
    """Least-squares 2x2 B with B f_k ~ s_k g_k."""
    X = f; Y = g * s[:, None]
    Bt, *_ = np.linalg.lstsq(X, Y, rcond=None)
    return Bt.T


def match_constellation(f, peaks, tol_rel=0.012, tol_abs=0.0018, scale_range=(0.45, 2.3), min_inliers=4):
    """RANSAC-like: hypotheses from pairs of pilots and ordered pairs of (+-) peaks. Returns (B, n_inliers, assignment) or None."""
    K, M = len(f), len(peaks)
    best = None
    pk = np.concatenate([peaks, -peaks], axis=0)                          # both signs of every peak
    for i in range(min(K, 6)):
        for j in range(i + 1, min(K, 6)):
            Fm = np.array([f[i], f[j]]).T                                  # 2x2, columns f_i, f_j
            if abs(np.linalg.det(Fm)) < 1e-4:
                continue
            Finv = np.linalg.inv(Fm)
            ni, nj = np.linalg.norm(f[i]), np.linalg.norm(f[j])
            ra = np.linalg.norm(pk, axis=1)
            ok_a = np.where((ra / ni > scale_range[0]) & (ra / ni < scale_range[1]))[0]
            ok_b = np.where((ra / nj > scale_range[0]) & (ra / nj < scale_range[1]))[0]
            if len(ok_a) == 0 or len(ok_b) == 0:
                continue
            ga = pk[ok_a]; gb = pk[ok_b]
            G = np.stack([np.repeat(ga[:, None, :], len(gb), 1), np.repeat(gb[None, :, :], len(ga), 0)], axis=-1)   # (na, nb, 2, 2): columns g_a, g_b
            Bh = G @ Finv                                                  # (na, nb, 2, 2)
            det = np.linalg.det(Bh)
            keep = (np.abs(det) > scale_range[0] ** 2 * 0.5) & (np.abs(det) < scale_range[1] ** 2 * 2)
            ia, ib = np.where(keep)
            if len(ia) == 0:
                continue
            Bc = Bh[ia, ib]                                                # (H, 2, 2)
            pred = np.einsum("hab,kb->hka", Bc, f)                         # (H, K, 2)
            d = np.linalg.norm(pred[:, :, None, :] - pk[None, None, :, :], axis=3).min(axis=2)    # (H, K) distance to nearest +-peak
            tol = np.maximum(tol_abs, tol_rel * np.linalg.norm(pred, axis=2))
            inl = (d < tol).sum(axis=1)
            cost = np.where(d < tol, d, tol).sum(axis=1)
            h = np.argmax(inl * 10 - cost / tol.mean())
            if best is None or inl[h] > best[1] or (inl[h] == best[1] and cost[h] < best[3]):
                best = (Bc[h], int(inl[h]), (i, j), float(cost[h]))
    if best is None or best[1] < min_inliers:
        return None
    return best


# ---- constellation search on the spectrum map (fallback of the peak-based matching) -------------------------------------------------------------
HOUGH_SCALE = (0.25, 2.5)    # |g| / |f| searched by the fallback (the peak-based matcher stops at 0.45; a 9:16 crop of a 576p source upscaled to 720p is exactly 0.45)
HOUGH_MARGIN = 4.0           # accept the best hypothesis only if its score exceeds the best score of the decoy constellations by this much
HOUGH_N_NULL = 6             # decoy constellations scored on the same spectrum map
HOUGH_ENABLED = True         # module switch (experiments compare estimator versions in one process)


def _pool3(S):
    p = np.pad(S, 1, mode="wrap"); out = S.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            out = np.maximum(out, p[1 + dy:1 + dy + S.shape[0], 1 + dx:1 + dx + S.shape[1]])
    return out


def _grid_scores(f, L, scales, ths, mir, fmax=0.49):
    """Score of every (scale, angle) hypothesis for one mirror state: sum over the pilots of log(1 + local SNR) at the predicted spectral position
    (positive half plane, 3x3 max-pooled map L). Returns (len(scales), len(ths))."""
    h, w = L.shape
    fm = f * np.array([1.0, mir]); c, s_ = np.cos(ths), np.sin(ths)
    gx0 = c[:, None] * fm[None, :, 0] - s_[:, None] * fm[None, :, 1]; gy0 = s_[:, None] * fm[None, :, 0] + c[:, None] * fm[None, :, 1]
    out = np.empty((len(scales), len(ths)))
    for i, sc in enumerate(scales):
        gx, gy = sc * gx0, sc * gy0
        ok = (np.abs(gx) < fmax).all(axis=1) & (np.abs(gy) < fmax).all(axis=1)
        neg = (gy < 0) | ((gy == 0) & (gx < 0)); gx = np.where(neg, -gx, gx); gy = np.where(neg, -gy, gy)
        ix = np.rint(gx * w).astype(int) % w; iy = np.rint(gy * h).astype(int) % h
        sco = L[iy, ix].sum(axis=1); sco[~ok] = -1.0
        out[i] = sco
    return out


def _search_similarity(f, L, s_range, ds=0.008, dth=np.deg2rad(0.4)):
    """Best (score, mirror, scale, angle) over the similarity(+mirror) hypotheses B = s R(th) diag(1, mir); B and -B are the same hypothesis for a real signal,
    so th covers [0, pi). A coarse grid is followed by a fine grid around the best cell."""
    scales = np.exp(np.arange(np.log(s_range[0]), np.log(s_range[1]) + 1e-9, ds)); ths = np.arange(0.0, np.pi, dth)
    best = (-1.0, 1.0, 1.0, 0.0)
    for mir in (1.0, -1.0):
        G_ = _grid_scores(f, L, scales, ths, mir)
        i, j = np.unravel_index(int(np.argmax(G_)), G_.shape)
        if G_[i, j] > best[0]:
            best = (float(G_[i, j]), mir, float(scales[i]), float(ths[j]))
    sc0, mir, s0, th0 = best
    scales2 = s0 * np.exp(np.arange(-1.5, 1.51, 0.25) * ds); ths2 = th0 + np.arange(-1.5, 1.51, 0.25) * dth
    G2 = _grid_scores(f, L, scales2, ths2, mir); i, j = np.unravel_index(int(np.argmax(G2)), G2.shape)
    return (float(G2[i, j]), mir, float(scales2[i]), float(ths2[j])) if G2[i, j] > sc0 else best


def hough_constellation(f, mhp, key, K, band, s_range=HOUGH_SCALE, margin=HOUGH_MARGIN, n_null=HOUGH_N_NULL):
    """Fallback when the peak-based matcher finds nothing: exhaustive search of the key's pilot constellation over similarity + mirror transforms on the
    spectrum-contrast map, with a decoy-constellation null on the same map. Returns (B, score, null_max) or None. It integrates all K pilots coherently
    in power (no per-peak threshold), so it also works when individual peaks are below the 8x contrast bar of find_peaks."""
    _, S = _spectrum_snr(mhp)
    L = np.log1p(np.minimum(_pool3(S), 400.0))
    sc, mir, s, th = _search_similarity(f, L, s_range)
    null = []
    for d in range(n_null):
        fd, _ = pilot_constellation(f"{key}|hough-null{d}", K, band[0], band[1])
        null.append(_search_similarity(fd, L, s_range)[0])
    nmax = float(max(null)) if null else 0.0
    if sc < nmax + margin:
        return None
    B = s * np.array([[np.cos(th), -np.sin(th)], [np.sin(th), np.cos(th)]]) @ np.diag([1.0, mir])
    return B, float(sc), nmax


N_LOCAL_MAXIMA = 128     # translation-score maxima refined per sign (EXP-046: 24, was the 3 best raw maxima; EXP-050: 128 — the true 1080p translation had raw rank 49 of ~316k)
N_CANDIDATES = 6         # geometric hypotheses kept for the payload-statistic selection in pipeline.decode_geometric


def estimate(mean_f, key, canvas, K=8, verbose=False, band=(0.075, 0.26)):
    """Estimate the affine map x' = A x + t (canonical canvas (w, h) -> received) from the temporal-mean luma. Returns dict or None."""
    f, phi = pilot_constellation(key, K, band[0], band[1])
    mhp = _highpass(mean_f)
    peaks, snr, _ = find_peaks(mhp)
    mt = match_constellation(f, peaks) if len(peaks) >= 4 else None
    res = _estimate_with_B(mhp, f, phi, canvas, K, mt[0], mt[1], peaks, "peaks") if mt is not None else None
    if res is None and HOUGH_ENABLED:                    # fallback (EXP-050): exhaustive constellation search on the spectrum map; also taken when the peak-based
        hc = hough_constellation(f, mhp, key, K, band)   # match was weak and the refinement of its matrix was rejected
        if hc is not None:
            res = _estimate_with_B(mhp, f, phi, canvas, K, hc[0], 0, peaks, "constellation-search")
    return res


def _estimate_with_B(mhp, f, phi, canvas, K, B, ninl, peaks, route):
    """Refine a first estimate B of the frequency-domain matrix (pilot DTFT ascent), recover the translation hypotheses from the pilot phases and rank
    them. Returns the estimate dict or None."""
    # refine B: iterate (assign signs by nearest, lsq); then local DTFT maximisation per pilot
    for _ in range(3 if route == "peaks" else 0):
        pred = f @ B.T
        s = np.ones(K); g = np.zeros((K, 2)); use = np.zeros(K, bool)
        pk = np.concatenate([peaks, -peaks])
        for k in range(K):
            d = np.linalg.norm(pk - pred[k], axis=1); a = int(np.argmin(d))
            if d[a] < max(0.0018, 0.012 * np.linalg.norm(pred[k])):
                g[k] = pk[a]; use[k] = True
        if use.sum() >= 3:
            B = _lsq_B(f[use], g[use], np.ones(use.sum()))
    # sub-bin refinement of every pilot frequency by DTFT magnitude ascent, then refit B
    h, w = mhp.shape
    pred = f @ B.T
    gref = pred.copy(); mag = np.zeros(K)
    for k in range(K):
        g0 = pred[k].copy(); step = 1.0 / max(h, w)
        best = abs(dtft(mhp, g0))
        for _ in range(8):
            improved = False
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    c = g0 + step * np.array([dx, dy]) * 0.5
                    v = abs(dtft(mhp, c))
                    if v > best:
                        best, g0, improved = v, c, True
            if not improved:
                step *= 0.5
        gref[k] = g0; mag[k] = best
    B = _lsq_B(f, gref, np.ones(K))
    sv = np.linalg.svd(B, compute_uv=False)
    sv_lo, sv_hi, cd_lo, cd_hi = (0.4, 2.5, 0.43, 2.3) if route == "peaks" else (0.2, 5.0, 0.2, 5.0)
    if not (np.all(np.isfinite(B)) and sv.min() >= sv_lo and sv.max() <= sv_hi):                      # degenerate refinement (spurious peaks, e.g. an unmarked frame):
        return None                                                                              # without this guard the translation window grew to ~25000 px and
    # translation from the pilot phases, for both candidate signs of B (the sign distinguishes a 180-degree rotation from the identity)
    cand_list = []
    ih, iw = mhp.shape
    for sig in (1.0, -1.0):
        g = f @ (sig * B).T
        Z = np.array([dtft(mhp, g[k]) for k in range(K)])
        amp = np.abs(Z); ph = np.angle(Z)
        Asig = np.linalg.inv(sig * B).T
        tc = np.array([iw / 2.0, ih / 2.0]) - Asig @ np.array([canvas[0] / 2.0, canvas[1] / 2.0])
        sA = float(np.sqrt(abs(np.linalg.det(Asig))))
        hx, hy = 0.5 * iw + 0.55 * sA * canvas[0], 0.5 * ih + 0.55 * sA * canvas[1]
        hx, hy = min(hx, 4000.0), min(hy, 4000.0)
        tx = np.arange(tc[0] - hx, tc[0] + hx + 1, 1.0); ty = np.arange(tc[1] - hy, tc[1] + hy + 1, 1.0)
        c = amp * np.exp(1j * (ph - phi))
        EX = np.exp(2j * np.pi * g[:, 0:1] * tx[None, :]); EY = np.exp(2j * np.pi * g[:, 1:2] * ty[None, :])
        sc = np.real((EY.T * c[None, :]) @ EX)
        # local maxima of the integer-grid score. The grid samples the true peak up to 0.5 px off, which for pilots near 0.28 cycles/px costs up to
        # ~35 % of its height, so a spurious lattice point sampled "on peak" can outrank it (EXP-046: the truth was missed on 1080p frames when only the
        # 3 best raw maxima were refined). Refine many maxima and rank them by their REFINED coherence below.
        pad_ = np.pad(sc, 1, constant_values=-np.inf)
        ism = np.ones(sc.shape, dtype=bool)
        for dy_ in (-1, 0, 1):
            for dx_ in (-1, 0, 1):
                if dy_ or dx_:
                    ism &= sc >= pad_[1 + dy_:1 + dy_ + sc.shape[0], 1 + dx_:1 + dx_ + sc.shape[1]]
        ys_, xs_ = np.nonzero(ism)
        top_ = np.argsort(-sc[ys_, xs_])[:N_LOCAL_MAXIMA]
        for o in top_:
            iy, ix = int(ys_[o]), int(xs_[o])
            cand_list.append((float(sc[iy, ix]), sig, np.array([tx[ix], ty[iy]]), Z.copy(), g.copy()))
    cand_list.sort(key=lambda c: -c[0])
    cands = []
    for scr, sig, t, Z, g in cand_list:
        amp = np.abs(Z); ph = np.angle(Z)
        def score(tt):
            return float(np.sum(amp * np.cos(ph - phi + 2 * np.pi * (g @ tt))))
        st, cur = 0.5, score(t)
        for _ in range(40):
            moved = False
            for d in ((st, 0), (-st, 0), (0, st), (0, -st)):
                v = score(t + np.array(d))
                if v > cur:
                    cur, t, moved = v, t + np.array(d), True
            if not moved:
                st *= 0.5
                if st < 0.01:
                    break
        Bs = sig * B
        sv = np.linalg.svd(Bs, compute_uv=False)
        if sv.max() > cd_hi or sv.min() < cd_lo:
            continue
        if any(c_["sig"] == sig and np.abs(c_["t"] - t).max() < 2.0 for c_ in cands):          # the same peak reached from two grid maxima
            continue
        cands.append({"A": np.linalg.inv(Bs).T, "t": t, "B": Bs, "sig": sig, "coherence": cur / max(float(amp.sum()), 1e-12), "mag": mag})
    cands.sort(key=lambda c_: -c_["coherence"])
    cands = cands[:N_CANDIDATES]
    if not cands:
        return None
    rng = np.random.default_rng(1)
    ctl = []
    for _ in range(24):
        r = rng.uniform(0.07, 0.26); th = rng.uniform(0, np.pi)
        c = r * np.array([np.cos(th), np.sin(th)])
        if min(np.linalg.norm(c - q) for q in gref) > 0.01 and min(np.linalg.norm(c + q) for q in gref) > 0.01:
            ctl.append(abs(dtft(mhp, c)))
    null = float(np.sqrt(np.mean(np.square(ctl)))) if ctl else 1.0
    out = dict(cands[0])
    out.update({"inliers": (ninl if route == "peaks" else None), "snr": float(np.median(mag) / max(null, 1e-9)), "null_mag": null, "cands": cands, "route": route})
    return out


# ----------------------------------------------------------------------------- resampling
class Resampler:
    """Resample a received luma plane onto the canonical canvas: out(x) = received(A x + t) with a bicubic (Catmull-Rom) kernel.
    Indices and weights are precomputed once because the map is the same for every frame."""
    def __init__(self, A, t, out_shape, in_shape):
        H, W = out_shape; h, w = in_shape
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float64)
        sx = A[0, 0] * xx + A[0, 1] * yy + t[0]
        sy = A[1, 0] * xx + A[1, 1] * yy + t[1]
        ix = np.floor(sx).astype(np.int32); iy = np.floor(sy).astype(np.int32)
        fx = (sx - ix).astype(np.float32); fy = (sy - iy).astype(np.float32)
        self.inside = (sx >= 1) & (sx <= w - 3) & (sy >= 1) & (sy <= h - 3)
        self.shape_in = (h, w)
        def cr(tt):
            tt2, tt3 = tt * tt, tt * tt * tt
            return [(-0.5 * tt3 + tt2 - 0.5 * tt), (1.5 * tt3 - 2.5 * tt2 + 1), (-1.5 * tt3 + 2 * tt2 + 0.5 * tt), (0.5 * tt3 - 0.5 * tt2)]
        wx, wy = cr(fx), cr(fy)
        ix = np.clip(ix, 1, w - 3); iy = np.clip(iy, 1, h - 3)
        self.idx, self.w = [], []
        for j in range(4):
            for i in range(4):
                self.idx.append(((iy + j - 1) * w + (ix + i - 1)).astype(np.int64).ravel())
                self.w.append((wy[j] * wx[i]).ravel())
        self.out_shape = (H, W)

    def apply(self, y):
        flat = y.astype(np.float32).ravel()
        acc = np.zeros(self.idx[0].shape[0], dtype=np.float32)
        for idx, wt in zip(self.idx, self.w):
            acc += flat[idx] * wt
        out = acc.reshape(self.out_shape)
        out = np.where(self.inside, out, 0.0)
        return np.clip(np.rint(out), 0, 255).astype(np.uint8)
