"""Independent marker detector/decoder. Shares only the specification (spec.py), payload schema and DCT math with the
embedder; it never imports the encoder. It is BLIND: it needs the key and canvas geometry but not the original video."""
from dataclasses import dataclass
import numpy as np
from . import dct, payload, fec
from .spec import Params, Layout, BLOCK, positions


@dataclass
class Result:
    bits: np.ndarray
    z: np.ndarray              # per-bit confidence (signed statistic / rms)
    crc_ok: bool
    version: int
    content_id: int
    n_frames: int
    mean_abs_z: float

    @property
    def detected(self):
        return bool(self.crc_ok and self.version == payload.VERSION)


class Detector:
    def __init__(self, p: Params, weighting="none"):
        """weighting: "none" (equal) or "inv_e" (ss only: each block's statistic is divided by e + mean(e), where e is the
        block's energy at the used DCT positions, i.e. an estimate of host interference; blind, parameter-free)."""
        self.p = p
        self.weighting = weighting
        self.lay = Layout(p)
        self.S = np.zeros(p.nbits)
        self.Q = np.zeros(p.nbits)
        self.n = 0

    def coefs_for(self, y, phase=(0, 0)):
        """Block DCT of the received luma plane for a given in-frame grid phase (whole blocks only)."""
        px, py = phase
        h = (y.shape[0] - py) // BLOCK * BLOCK
        w = (y.shape[1] - px) // BLOCK * BLOCK
        return dct.dct_blocks(dct.to_blocks(y[py:, px:].astype(np.float32), h, w))

    def _stat_from_coefs(self, coefs, frame_idx, shift):
        p, lay = self.p, self.lay
        sx, sy = shift
        # shift > 0: the received frame is cropped (its first block sits `shift` canonical blocks into the layout);
        # shift < 0: the received frame is padded (its first |shift| blocks lie outside the canonical canvas and are dropped).
        cx0, cy0, lx, ly = max(0, -sx), max(0, -sy), max(0, sx), max(0, sy)
        coefs = coefs[cy0:, cx0:]
        nby, nbx = min(coefs.shape[0], lay.nby - ly), min(coefs.shape[1], lay.nbx - lx)
        if nby <= 0 or nbx <= 0:
            return None
        coefs = coefs[:nby, :nbx]
        sl = (slice(ly, ly + nby), slice(lx, lx + nbx))
        idx, sg, dither = lay.bit_idx[sl], lay.signs[sl], lay.dither[sl]
        stat = np.zeros((nby, nbx), dtype=np.float64)
        if p.method == "ss":
            need_e = self.weighting == "inv_e"                 # block energy is only used by the inv_e weighting (was computed, then discarded, for every detector)
            e = np.zeros((nby, nbx), dtype=np.float64) if need_e else None
            mk = None
            if self.weighting.startswith("mask:"):
                from .perceptual import watson_mask
                mk = watson_mask(coefs) ** float(self.weighting.split(":")[1])     # blind: mask estimated from the received coefficients
            for j, (u, v) in enumerate(positions(p)):
                w = 1.0 if mk is None else mk[:, :, u, v]
                stat += sg[:, :, j] * coefs[:, :, u, v] * w
                if need_e:
                    e += coefs[:, :, u, v].astype(np.float64) ** 2
            stat *= lay.tsign(frame_idx)
            if self.weighting == "inv_e":
                stat = stat / (e + e.mean() + 1e-9)
        else:
            step = p.strength
            for j, (u, v) in enumerate(positions(p)):
                c = coefs[:, :, u, v]
                d = dither[:, :, j]
                q0 = step * np.round((c - d) / step) + d
                q1 = step * np.round((c - d - step / 2) / step) + d + step / 2
                stat += np.abs(c - q0) - np.abs(c - q1)         # >0 -> closer to the "1" lattice
        return idx, stat

    def update(self, y, frame_idx=0, phase=(0, 0), shift=(0, 0)):
        self.update_coefs(self.coefs_for(y, phase), frame_idx, shift)

    def update_coefs(self, coefs, frame_idx=0, shift=(0, 0)):
        r = self._stat_from_coefs(coefs, frame_idx, shift)
        if r is None:
            return
        idx, stat = r
        self.S += np.bincount(idx.ravel(), weights=stat.ravel(), minlength=self.p.nbits)
        self.Q += np.bincount(idx.ravel(), weights=(stat ** 2).ravel(), minlength=self.p.nbits)
        self.n += 1

    def result(self) -> Result:
        z = self.S / np.sqrt(np.maximum(self.Q, 1e-12))
        bits = (self.S > 0).astype(np.int8)
        if self.p.fec:
            bits = fec.decode_soft(-z)             # z>0 means coded bit 1 -> soft input favours 1 when negative
        u = payload.unpack(bits)
        return Result(bits, z, u["crc_ok"], u["version"], u["content_id"], self.n, float(np.mean(np.abs(z))))


def search_alignment(p: Params, frames, max_shift=2, signed=False):
    """Find (phase, shift) for cropped video: phase = block-grid offset inside the received frame (0..7 each),
    shift = integer block offset into the canonical grid. Score = mean |z| over bits on the given frames.
    The DCT is computed once per (frame, phase); shifts only re-index the key-derived layout."""
    best, best_score = ((0, 0), (0, 0)), -1.0
    base = Detector(p)
    for py in range(BLOCK):
        for px in range(BLOCK):
            cache = [base.coefs_for(fr, (px, py)) for fr in frames]
            rng = range(-max_shift, max_shift + 1) if signed else range(max_shift + 1)
            for sy in rng:
                for sx in rng:
                    d = Detector(p)
                    d.lay = base.lay
                    for i, c in enumerate(cache):
                        r = d._stat_from_coefs(c, i, (sx, sy))
                        if r is None:
                            continue
                        idx, stat = r
                        d.S += np.bincount(idx.ravel(), weights=stat.ravel(), minlength=p.nbits)
                        d.Q += np.bincount(idx.ravel(), weights=(stat ** 2).ravel(), minlength=p.nbits)
                        d.n += 1
                    if d.n == 0:
                        continue
                    sc = d.result().mean_abs_z
                    if sc > best_score:
                        best, best_score = ((px, py), (sx, sy)), sc
    return best
