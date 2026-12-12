"""Registry of content signatures: the marker carries only a 28-bit registry key, not a hash of the content (EXP-008: a hash of the
signature is unstable under re-encoding). A received file is identified by nearest-neighbour matching of its visual signature
(and optionally audio fingerprint) against the registered ones, tolerating a small temporal offset.
Thresholds come from EXP-008 (12 segments of ONE video, 6 visual transforms: same-content max distance 0.064, different-content min
0.206); they are local calibration, not general constants, and must be re-measured on a larger registry before real use."""
import json
import numpy as np
from .signature import hamming_mean

VISUAL_ACCEPT = 0.13      # midpoint of EXP-008 same-max (0.064) and different-min (0.206)


def _best_offset_distance(q, ref, max_offset):
    """Smallest mean Hamming distance over sample shifts in [-max_offset, max_offset] (samples are 0.5 s apart)."""
    best, best_o = 1.0, 0
    for o in range(-max_offset, max_offset + 1):
        a, b = (q[o:], ref) if o >= 0 else (q, ref[-o:])
        if min(len(a), len(b)) < 2:
            continue
        d = hamming_mean(a, b)
        if d < best:
            best, best_o = d, o
    return best, best_o


class Registry:
    def __init__(self):
        self._items = {}                       # id -> visual signature (n,63) uint8

    def add(self, content_id, vsig):
        if not (0 <= int(content_id) < 1 << 28):
            raise ValueError("content id must fit in 28 bits")
        if content_id in self._items:
            raise ValueError("content id already registered")
        self._items[int(content_id)] = np.asarray(vsig, dtype=np.uint8)

    def __len__(self):
        return len(self._items)

    def match(self, vsig, max_offset=4, accept=VISUAL_ACCEPT):
        """Return {id, distance, offset, margin, accepted}. margin = distance of the runner-up minus the best (large = unambiguous).
        accepted is False when the best distance exceeds `accept` (no registered item matches)."""
        if not self._items:
            return {"id": None, "distance": 1.0, "offset": 0, "margin": 0.0, "accepted": False}
        scored = sorted((*_best_offset_distance(np.asarray(vsig, dtype=np.uint8), s, max_offset), i) for i, s in self._items.items())
        d, o, i = scored[0]
        margin = (scored[1][0] - d) if len(scored) > 1 else 1.0 - d
        return {"id": i if d <= accept else None, "distance": round(d, 4), "offset": o, "margin": round(margin, 4), "accepted": bool(d <= accept)}

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump({str(i): np.packbits(s.ravel()).tobytes().hex() + f":{s.shape[0]}" for i, s in self._items.items()}, f)

    @classmethod
    def load(cls, path):
        r = cls()
        with open(path, encoding="utf-8") as f:
            for k, v in json.load(f).items():
                hexs, n = v.split(":")
                bits = np.unpackbits(np.frombuffer(bytes.fromhex(hexs), dtype=np.uint8))[: int(n) * 63]
                r.add(int(k), bits.reshape(int(n), 63))
        return r
