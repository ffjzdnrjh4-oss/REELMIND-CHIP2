"""Independent marker detector/decoder. Shares only the specification (spec.py), payload schema and DCT math with the
embedder; it never imports the encoder. It is BLIND: it needs the key and canvas geometry but not the original video."""
from dataclasses import dataclass
import numpy as np
from . import dct, payload
from .spec import Params, Layout, POSITIONS, BLOCK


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
    def __init__(self, p: Params):
        self.p = p
        self.lay = Layout(p)
        self.S = np.zeros(payload.NBITS)
        self.Q = np.zeros(payload.NBITS)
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
        nby, nbx = min(coefs.shape[0], lay.nby - sy), min(coefs.shape[1], lay.nbx - sx)
        if nby <= 0 or nbx <= 0:
            return None
        coefs = coefs[:nby, :nbx]
        sl = (slice(sy, sy + nby), slice(sx, sx + nbx))
        idx, sg, dither = lay.bit_idx[sl], lay.signs[sl], lay.dither[sl]
        stat = np.zeros((nby, nbx), dtype=np.float64)
        if p.method == "ss":
            for j, (u, v) in enumerate(POSITIONS[: p.n_pos]):
                stat += sg[:, :, j] * coefs[:, :, u, v]
            stat *= lay.tsign(frame_idx)
        else:
            step = p.strength
            for j, (u, v) in enumerate(POSITIONS[: p.n_pos]):
                c = coefs[:, :, u, v]
                d = dither[:, :, j]
                q0 = step * np.round((c - d) / step) + d
                q1 = step * np.round((c - d - step / 2) / step) + d + step / 2
                stat += np.abs(c - q0) - np.abs(c - q1)         # >0 -> closer to the "1" lattice
        return idx, stat

    def update(self, y, frame_idx=0, phase=(0, 0), shift=(0, 0)):
        r = self._stat_from_coefs(self.coefs_for(y, phase), frame_idx, shift)
        if r is None:
            return
        idx, stat = r
        self.S += np.bincount(idx.ravel(), weights=stat.ravel(), minlength=payload.NBITS)
        self.Q += np.bincount(idx.ravel(), weights=(stat ** 2).ravel(), minlength=payload.NBITS)
        self.n += 1

    def result(self) -> Result:
        bits = (self.S > 0).astype(np.int8)
        z = self.S / np.sqrt(np.maximum(self.Q, 1e-12))
        u = payload.unpack(bits)
        return Result(bits, z, u["crc_ok"], u["version"], u["content_id"], self.n, float(np.mean(np.abs(z))))


def search_alignment(p: Params, frames, max_shift=2):
    """Find (phase, shift) for cropped video: phase = block-grid offset inside the received frame (0..7 each),
    shift = integer block offset into the canonical grid. Score = mean |z| over bits on the given frames.
    The DCT is computed once per (frame, phase); shifts only re-index the key-derived layout."""
    best, best_score = ((0, 0), (0, 0)), -1.0
    base = Detector(p)
    for py in range(BLOCK):
        for px in range(BLOCK):
            cache = [base.coefs_for(fr, (px, py)) for fr in frames]
            for sy in range(max_shift + 1):
                for sx in range(max_shift + 1):
                    d = Detector(p)
                    d.lay = base.lay
                    for i, c in enumerate(cache):
                        r = d._stat_from_coefs(c, i, (sx, sy))
                        if r is None:
                            continue
                        idx, stat = r
                        d.S += np.bincount(idx.ravel(), weights=stat.ravel(), minlength=payload.NBITS)
                        d.Q += np.bincount(idx.ravel(), weights=(stat ** 2).ravel(), minlength=payload.NBITS)
                        d.n += 1
                    if d.n == 0:
                        continue
                    sc = d.result().mean_abs_z
                    if sc > best_score:
                        best, best_score = ((px, py), (sx, sy)), sc
    return best
