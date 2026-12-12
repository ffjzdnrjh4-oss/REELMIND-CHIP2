"""Small shared helpers for experiments: decode a received file with several detector variants in one pass."""
import numpy as np
from . import video_io, metrics
from .detector import Detector


def decode_file(path, specs, canvas, true_bits=None):
    """specs: list of (label, Params, weighting). The file is rescaled to `canvas` (w,h) if its size differs. DCT is computed
    once per frame and shared by all detectors. Returns {label: {detected, mean_abs_z[, ber, exact]}}."""
    W, H = canvas
    dets = {lab: Detector(p, weighting=w) for lab, p, w in specs}
    info = video_io.probe(path)
    scale = None if (info["width"], info["height"]) == (W, H) else (W, H)
    first = next(iter(dets.values()))
    for i, (y, _, _) in enumerate(video_io.read_frames(path, scale_to=scale)):
        coefs = first.coefs_for(y)
        for d in dets.values():
            d.update_coefs(coefs, i)
    out = {}
    for lab, d in dets.items():
        r = d.result()
        row = {"detected": r.detected, "mean_abs_z": round(r.mean_abs_z, 3)}
        if true_bits is not None:
            row["ber"] = metrics.ber(r.bits, true_bits)
            row["exact"] = bool(r.detected and np.array_equal(r.bits, true_bits))
        out[lab] = row
    return out
