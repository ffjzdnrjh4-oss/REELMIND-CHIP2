"""Self-synchronising geometry recovery for the PERIODIC-layout marker (Params.tile=(tbx,tby) blocks). The key-derived block->symbol layout and
signs repeat with period (8*tbx, 8*tby) px, so the marker energy itself puts a lattice of peaks into the autocorrelation of the (temporal-mean,
high-passed) received frame: no extra pilot energy is spent. Steps: (1) lattice vectors from autocorrelation peaks; (2) the four sign hypotheses
(covering mirror and 180 degrees; a tile with tbx != tby also separates 90 degrees); (3) for each, resample the mean frame to the canonical canvas,
fold it modulo the tile and cross-correlate with the known per-symbol carriers (FFT) to get the cyclic shift = translation modulo the lattice and
to pick the right hypothesis; (4) the returned (A, t) feed geometry.Resampler. Lab prototype; numpy only."""
import numpy as np
from . import dct
from .spec import Layout, positions, BLOCK
from .geometry import Resampler, _highpass

_BASIS = {}


def _basis(u, v):
    k = (u, v)
    if k not in _BASIS:
        E = np.zeros((8, 8)); E[u, v] = 1.0
        _BASIS[k] = dct.C.T @ E @ dct.C
    return _BASIS[k]


def tile_carriers(p, lay=None):
    """(nbits, Ty, Tx) float32 unit-amplitude carrier images of one tile (px)."""
    lay = lay or Layout(p)
    tbx, tby = p.tile
    car = np.zeros((p.nbits, tby * BLOCK, tbx * BLOCK), dtype=np.float32)
    pos = positions(p)
    for i in range(tby):
        for j in range(tbx):
            s = int(lay.tile_bit_idx[i, j])
            blk = sum(float(lay.tile_signs[i, j, k]) * _basis(u, v) for k, (u, v) in enumerate(pos))
            car[s, i * 8:(i + 1) * 8, j * 8:(j + 1) * 8] += blk
    return car


def constant_mask(mean_f, win=9, tol=0.06):
    """True where the mean frame is locally constant (black borders / letterbox / rotation fill / flat bars): such regions carry no marker and, after
    high-pass filtering, only create giant edge artefacts, so they (dilated by `win`) are excluded from the autocorrelation."""
    m = mean_f.astype(np.float64); k = win
    def box(x):
        c = np.cumsum(np.cumsum(np.pad(x, ((1, 0), (1, 0))), 0), 1)
        b = (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)
        return np.pad(b, ((k // 2, x.shape[0] - b.shape[0] - k // 2), (k // 2, x.shape[1] - b.shape[1] - k // 2)), mode="edge")
    sd = np.sqrt(np.maximum(box(m * m) - box(m) ** 2, 0.0))
    const = (sd < tol) & (m < 24.0)                                       # black fill only: smooth bright walls must stay (their high-pass is ~0 anyway)
    return box(const.astype(np.float64)) > 1.0 / (k * k) * 0.5            # dilate: any constant pixel within the window


def _boxmean(x, k):
    pad = np.pad(x, k // 2, mode="wrap")
    c = np.cumsum(np.cumsum(np.pad(pad, ((1, 0), (1, 0))), 0), 1)
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


def autocorr_norm(mhp, valid=None, band=(0.04, 0.32), whiten_k=9):
    """Whitened, mask-normalised autocorrelation of the high-passed temporal-mean frame. Whitening divides the power spectrum by its local mean
    (so the host's smooth 1/f spectrum flattens and the marker's periodic LINE spectrum stands out), restricted to the marker's radial band.
    Returns (R centred at [h, w], h, w)."""
    h, w = mhp.shape
    if valid is None:
        valid = np.ones_like(mhp, dtype=np.float32)
    taper = np.outer(np.minimum(1.0, np.minimum(np.arange(h), np.arange(h)[::-1]) / 24.0),
                     np.minimum(1.0, np.minimum(np.arange(w), np.arange(w)[::-1]) / 24.0)).astype(np.float32)
    x = (mhp * valid * taper).astype(np.float32)
    F = np.fft.fft2(x, s=(2 * h, 2 * w))
    P = np.abs(F) ** 2
    ky = np.fft.fftfreq(2 * h)[:, None]; kx = np.fft.fftfreq(2 * w)[None, :]
    rad = np.sqrt(kx ** 2 + ky ** 2)
    Pn = P / (_boxmean(P, whiten_k) + 1e-9) - 1.0
    Pn = np.where((rad >= band[0]) & (rad <= band[1]), Pn, 0.0)
    R = np.fft.fftshift(np.real(np.fft.ifft2(Pn)))
    vv = (valid * taper).astype(np.float32)
    Fm = np.fft.fft2(vv, s=(2 * h, 2 * w))
    N = np.fft.fftshift(np.real(np.fft.ifft2(np.abs(Fm) ** 2)))                              # overlap of the weighting masks at every lag
    R = R * (N.max() / np.maximum(N, 0.05 * N.max()))
    return R.astype(np.float64), h, w


def _peak_sub(R, cy, cx, r=2):
    """Local maximum of R near integer (cy, cx) within +-r, refined by a 3x3 parabola. Returns (y, x, value)."""
    ys, xs = slice(max(cy - r, 1), cy + r + 1), slice(max(cx - r, 1), cx + r + 1)
    win = R[ys, xs]
    iy, ix = np.unravel_index(np.argmax(win), win.shape)
    y0, x0 = ys.start + iy, xs.start + ix
    def par(a, b, c):
        d = a - 2 * b + c
        return 0.0 if abs(d) < 1e-30 else 0.5 * (a - c) / d
    dy = par(R[y0 - 1, x0], R[y0, x0], R[y0 + 1, x0]); dx = par(R[y0, x0 - 1], R[y0, x0], R[y0, x0 + 1])
    return y0 + dy, x0 + dx, R[y0, x0]


def _peakness(R, d=3):
    """R minus the largest of its 8 neighbours at distance d: positive only at true 2-D peaks (a ridge along an image edge scores ~0)."""
    P = np.pad(R, d, mode="edge"); H, W = R.shape
    mx = np.full_like(R, -np.inf)
    for dy in (-d, 0, d):
        for dx in (-d, 0, d):
            if dy or dx:
                mx = np.maximum(mx, P[d + dy:d + dy + H, d + dx:d + dx + W])
    return R - mx


def _cands(R, h, w, lo, hi, half, n=10, nms=6):
    cy, cx = h, w
    Rv = R
    R = _peakness(R)
    ty = np.arange(-h, h)[:, None]; tx = np.arange(-w, w)[None, :]
    rad = np.sqrt(ty ** 2 + tx ** 2)
    valid = (rad >= lo) & (rad <= hi) & (np.abs(ty) < h - 3) & (np.abs(tx) < w - 3)
    if half:
        valid &= (ty > 0) | ((ty == 0) & (tx > 0))
    S = np.where(valid, R, -np.inf)
    out = []
    for _ in range(n):
        k = np.argmax(S)
        iy, ix = np.unravel_index(k, S.shape)
        if not np.isfinite(S[iy, ix]):
            break
        out.append((iy, ix))
        S[max(iy - nms, 0):iy + nms + 1, max(ix - nms, 0):ix + nms + 1] = -np.inf
    return out


def lattice(mhp, Tx, Ty, scale_range=(0.45, 2.3), max_aniso=1.25, valid=None, whiten=False, n_cand=24, nmax=3):
    """Best lattice basis (p, q) in lag units (x, y). Candidate peaks come from the autocorrelation; every candidate basis is scored by a COMB of
    the autocorrelation over all lattice points n1*p + n2*q (|n| <= nmax), which a true lattice satisfies at ~48 places and a spurious pair does not.
    Returns (M 2x2 with columns p, q, comb z-score) or None."""
    if whiten:
        R, h, w = autocorr_norm(mhp, valid)
    else:
        R, h, w = autocorr_raw(mhp, valid)
    box = lambda a, k: a
    sd = float(np.std(R[h // 2:h + h // 2, w // 2:w + w // 2])) + 1e-12
    c1 = _cands(R, h, w, scale_range[0] * Tx, min(scale_range[1] * Tx, 0.9 * w), True, n=n_cand)
    c2 = _cands(R, h, w, scale_range[0] * Ty, min(scale_range[1] * Ty, 0.9 * h), False, n=n_cand)
    pts = [(n1, n2) for n1 in range(-nmax, nmax + 1) for n2 in range(0, nmax + 1) if (n2 > 0 or n1 > 0)]
    def comb(p, q):
        tot, cnt = 0.0, 0
        for n1, n2 in pts:
            lag = n1 * p + n2 * q
            ix, iy = int(round(w + lag[0])), int(round(h + lag[1]))
            if not (3 <= iy < 2 * h - 3 and 3 <= ix < 2 * w - 3) or abs(lag[0]) > 0.9 * w or abs(lag[1]) > 0.9 * h:
                continue
            tot += float(R[iy - 1:iy + 2, ix - 1:ix + 2].max()); cnt += 1
        return (tot / max(cnt, 1)) / sd, cnt
    best = None
    for (y1, x1) in c1:
        p = np.array([x1 - w, y1 - h], float)
        for (y2, x2) in c2:
            q = np.array([x2 - w, y2 - h], float)
            if abs(p[0] * q[1] - p[1] * q[0]) < 0.2 * np.linalg.norm(p) * np.linalg.norm(q):
                continue
            sv = np.linalg.svd(np.stack([p / Tx, q / Ty], axis=1), compute_uv=False)
            if sv[0] / max(sv[1], 1e-9) > max_aniso:
                continue
            sc, cnt = comb(p, q)
            if cnt >= 8 and (best is None or sc > best[0]):
                best = (sc, p, q)
    if best is None:
        return None
    sc0, p, q = best
    rows, rhs = [], []
    for n1, n2 in pts:
        lag = n1 * p + n2 * q
        if abs(lag[0]) > w - 6 or abs(lag[1]) > h - 6:
            continue
        y, x, v = _peak_sub(R, int(round(h + lag[1])), int(round(w + lag[0])), 2)
        if v > 3.0 * sd and np.hypot(x - w - lag[0], y - h - lag[1]) < 2.5:
            rows.append([n1, n2]); rhs.append([x - w, y - h])
    if len(rows) >= 3:
        sol, *_ = np.linalg.lstsq(np.array(rows, float), np.array(rhs, float), rcond=None)
        p, q = sol[0], sol[1]
    return np.stack([p, q], axis=1), float(sc0)


def autocorr_raw(mhp, valid=None):
    """Plain mask-normalised autocorrelation minus its local mean (sharp peaks only)."""
    h, w = mhp.shape
    if valid is None:
        valid = np.ones_like(mhp, dtype=np.float32)
    x = (mhp * valid).astype(np.float32)
    F = np.fft.rfft2(x, s=(2 * h, 2 * w))
    R = np.fft.fftshift(np.fft.irfft2(np.abs(F) ** 2, s=(2 * h, 2 * w)))
    Fm = np.fft.rfft2(valid.astype(np.float32), s=(2 * h, 2 * w))
    N = np.fft.fftshift(np.fft.irfft2(np.abs(Fm) ** 2, s=(2 * h, 2 * w)))
    Rn = (R / np.maximum(N, 0.05 * h * w)).astype(np.float64)
    k = 25
    cs = np.cumsum(np.cumsum(np.pad(Rn, ((1, 0), (1, 0))), 0), 1)
    bx = (cs[k:, k:] - cs[:-k, k:] - cs[k:, :-k] + cs[:-k, :-k]) / (k * k)
    bx = np.pad(bx, ((k // 2, Rn.shape[0] - bx.shape[0] - k // 2), (k // 2, Rn.shape[1] - bx.shape[1] - k // 2)), mode="edge")
    return Rn - bx, h, w


def fold(img, valid, Tx, Ty):
    """Fold a (H, W) image modulo the tile (Ty rows, Tx cols); mean over valid pixels."""
    H, W = img.shape
    ny, nx = -(-H // Ty), -(-W // Tx)
    pad = ((0, ny * Ty - H), (0, nx * Tx - W))
    a = np.pad(img * valid, pad).reshape(ny, Ty, nx, Tx).sum(axis=(0, 2))
    c = np.pad(valid.astype(np.float32), pad).reshape(ny, Ty, nx, Tx).sum(axis=(0, 2))
    return a / np.maximum(c, 1), c


def estimate_tile(mean_f, p, scale_range=(0.45, 2.3)):
    """Blind estimate of x' = A x + t for a received mean frame. Returns dict(A, t, tau, quality, lat_quality, hyp) or None."""
    tbx, tby = p.tile
    Tx, Ty = tbx * BLOCK, tby * BLOCK
    mhp = _highpass(mean_f)
    valid = (~constant_mask(mean_f)).astype(np.float32)
    lat = lattice(mhp, Tx, Ty, scale_range, valid=valid)
    if lat is None:
        return None
    M, latq = lat
    carriers = tile_carriers(p)
    CF = np.conj(np.fft.rfft2(carriers))
    best = None
    for sp in (1, -1):
        for sq in (1, -1):
            A = np.stack([sp * M[:, 0] / Tx, sq * M[:, 1] / Ty], axis=1)
            sv = np.linalg.svd(A, compute_uv=False)
            if sv.max() > scale_range[1] * 1.05 or sv.min() < scale_range[0] * 0.95:
                continue
            c_in = np.array([mhp.shape[1] / 2.0, mhp.shape[0] / 2.0]); c_can = np.array([p.width / 2.0, p.height / 2.0])
            t0 = c_in - A @ c_can                                      # canonical centre -> received centre, so the resampled region is inside the image
            rs = Resampler(A, t0, (p.height, p.width), mhp.shape)
            out = rs.apply(np.clip(mhp * valid + 128.0, 0, 255).astype(np.float32)).astype(np.float32) - 128.0
            ok = rs.inside.astype(np.float32)
            F, cnt = fold(out, ok, Tx, Ty)
            F = F - F.mean()
            C = np.fft.irfft2(np.fft.rfft2(F)[None] * CF, s=F.shape)           # (nbits, Ty, Tx) cross-correlation for every cyclic shift
            Q = np.sum(C ** 2, axis=0)
            iy, ix = np.unravel_index(np.argmax(Q), Q.shape)
            qual = float(Q[iy, ix] / (np.median(Q) + 1e-12))
            if best is None or qual > best[0]:
                best = (qual, A, np.array([ix, iy], float), Q, t0)
    if best is None:
        return None
    qual, A, tau, Q, t0 = best
    ix, iy = int(tau[0]), int(tau[1])
    def par(a, b, c):
        d = a - 2 * b + c
        return 0.0 if abs(d) < 1e-30 else 0.5 * (a - c) / d
    tau = np.array([ix + par(Q[iy, (ix - 1) % Q.shape[1]], Q[iy, ix], Q[iy, (ix + 1) % Q.shape[1]]),
                    iy + par(Q[(iy - 1) % Q.shape[0], ix], Q[iy, ix], Q[(iy + 1) % Q.shape[0], ix])])
    tau = np.where(tau > np.array([Tx, Ty]) / 2, tau - np.array([Tx, Ty]), tau)
    return {"A": A, "t": t0 + A @ tau, "tau": tau, "quality": qual, "lat_quality": latq}
