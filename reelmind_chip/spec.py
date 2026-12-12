"""Shared marker specification: the ONLY thing embedder and detector have in common besides the DCT math.
Everything here is deterministic from (Params, SPEC_VERSION)."""
import hashlib
from dataclasses import dataclass
import numpy as np
from .payload import NBITS
from . import fec as fec_mod

SPEC_VERSION = 1
BLOCK = 8
# mid/low-frequency orthonormal-DCT positions (u=vertical freq, v=horizontal freq). Unexplored design choice, see docs.
POSITIONS = ((1, 3), (3, 1), (2, 2), (1, 4), (4, 1), (2, 3), (3, 2), (2, 4), (4, 2), (3, 3))
# Alternative position bands (all length 10; the first n_pos are used). "mid" is the default and the v1 specification.
BANDS = {
    "mid": POSITIONS,
    "low": ((1, 2), (2, 1), (1, 1), (0, 2), (2, 0), (0, 3), (3, 0), (1, 3), (3, 1), (2, 2)),
    "vlow": ((0, 1), (1, 0), (1, 1), (0, 2), (2, 0), (1, 2), (2, 1), (0, 3), (3, 0), (2, 2)),
}


def positions(p):
    return BANDS[p.band][: p.n_pos]


@dataclass(frozen=True)
class Params:
    method: str = "ss"          # "ss" spread-spectrum | "qim" dithered quantisation index modulation
    strength: float = 1.5       # ss: alpha (DCT units, before masking gain); qim: quantiser step delta
    key: str = "dev-key"
    width: int = 1280           # canonical embedding canvas (luma)
    height: int = 720
    n_pos: int = 10             # DCT positions used per block (ss default 10; qim typically 4)
    masking: bool = True        # ss only: scale by local block activity
    mask_ref: float = 6.0
    mask_floor: float = 0.35    # ss masking: minimum gain (0 = leave perfectly flat blocks unmarked)
    temporal: str = "static"    # "static" pattern or "pn" (pseudo-random per-frame sign)
    band: str = "mid"           # DCT position band, see BANDS (EXP-017/018)
    perc: str = "std"           # ss gain rule: "std" (block-activity gain, v1) | "watson" (amplitude = strength x Watson JND mask per coefficient; strength is then in JND units)
    amp_cap: float = 24.0       # watson mode: maximum per-coefficient amplitude (DCT units)
    tile: tuple = None          # (tbx, tby) blocks: layout repeats with this period (self-synchronising lattice, see geometry_tile.py); None = global random layout
    fec: bool = False           # True: payload is convolutionally coded (rate 1/2, K=7) -> 108 transmitted symbols

    @property
    def nbits(self):
        return fec_mod.coded_len(NBITS) if self.fec else NBITS

    def tag(self):
        return f"{self.method}-s{self.strength:g}-p{self.n_pos}-{'m' if self.masking else 'n'}{'W' if self.perc == 'watson' else ''}-{self.temporal}{'-fec' if self.fec else ''}{'' if self.band == 'mid' else '-' + self.band}{'' if not self.tile else '-t%dx%d' % self.tile}"


class Layout:
    """Key-derived block->bit map, per-position PN signs, per-position QIM dither."""
    def __init__(self, p: Params):
        self.p = p
        self.nby, self.nbx = p.height // BLOCK, p.width // BLOCK
        seed = int.from_bytes(hashlib.sha256(f"{p.key}|{SPEC_VERSION}|layout".encode()).digest()[:8], "little")
        rng = np.random.default_rng(seed)
        if p.tile:
            tbx, tby = p.tile
            n = tbx * tby
            flat = np.empty(n, dtype=np.int16)
            flat[rng.permutation(n)] = np.arange(n) % p.nbits
            reps = (-(-self.nby // tby), -(-self.nbx // tbx))
            self.tile_bit_idx = flat.reshape(tby, tbx)
            self.tile_signs = rng.choice(np.array([-1, 1], dtype=np.int8), size=(tby, tbx, len(POSITIONS)))
            self.bit_idx = np.tile(self.tile_bit_idx, reps)[: self.nby, : self.nbx]
            self.signs = np.tile(self.tile_signs, reps + (1,))[: self.nby, : self.nbx]
        else:
            n = self.nby * self.nbx
            flat = np.empty(n, dtype=np.int16)
            flat[rng.permutation(n)] = np.arange(n) % p.nbits         # balanced random assignment of blocks to bits
            self.bit_idx = flat.reshape(self.nby, self.nbx)
            self.signs = rng.choice(np.array([-1, 1], dtype=np.int8), size=(self.nby, self.nbx, len(POSITIONS)))
        self.dither = rng.random((self.nby, self.nbx, len(POSITIONS))).astype(np.float32) * max(p.strength, 1e-6)
        self._tseed = int.from_bytes(hashlib.sha256(f"{p.key}|{SPEC_VERSION}|time".encode()).digest()[:8], "little")

    def tsign(self, frame_idx):
        if self.p.temporal == "static":
            return 1
        return 1 if (np.random.default_rng(self._tseed + frame_idx).integers(0, 2)) else -1
