"""Small shared helpers for experiments: decode a received file with several detector variants in one pass."""
import numpy as np
from . import video_io, metrics
from .detector import Detector


def decode_file(path, specs, canvas, true_bits=None, keep_z=False):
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
        if keep_z:                                    # per-symbol statistics, so alternative decoders can be evaluated offline on identical data
            row["z"] = [round(float(v), 2) for v in r.z]
        if true_bits is not None:
            row["ber"] = metrics.ber(r.bits, true_bits)
            row["exact"] = bool(r.detected and np.array_equal(r.bits, true_bits))
        out[lab] = row
    return out


def decode_aligned(path, p, canvas=None, search_frames=3, max_shift=3, true_bits=None):
    """Decode a file whose block grid may be shifted (crop or pad of up to ~(8*max_shift+7) px at the top/left).
    Alignment (grid phase 0..7 in x,y and signed block shift) is chosen on the first `search_frames` frames by the largest mean|z|,
    then ONE detector decode with a single CRC test is made on all frames. The CRC is NOT tested per alignment candidate.
    Returns {detected, mean_abs_z, phase, shift[, ber, exact]}."""
    from .detector import search_alignment
    info = video_io.probe(path)
    W, H = canvas or (info["width"], info["height"])
    scale = None if (info["width"], info["height"]) == (W, H) else (W, H)
    frames = [y for y, _, _ in video_io.read_frames(path, scale_to=scale)]
    if not frames:
        raise RuntimeError("no frames decoded")
    phase, shift = search_alignment(p, frames[:search_frames], max_shift=max_shift, signed=True)
    d = Detector(p)
    for i, y in enumerate(frames):
        d.update(y, i, phase, shift)
    r = d.result()
    row = {"detected": r.detected, "mean_abs_z": round(r.mean_abs_z, 3), "phase": phase, "shift": shift}
    if true_bits is not None:
        row["ber"] = metrics.ber(r.bits, true_bits)
        row["exact"] = bool(r.detected and np.array_equal(r.bits, true_bits))
    return row


def decode_closed_set(path, p, canvas, ids, n_decoy_keys=8, alpha=1e-3, extra_null_keys=0, weighting="none"):
    """Closed-set identification with per-file null calibration. One pass over the file: the true-key detector, `n_decoy_keys` decoy-key
    detectors (their z vectors give the null scale of THIS file) and optionally `extra_null_keys` further decoy keys used only to measure
    false alarms in experiments. Returns dict(id, score, threshold, accepted, sigma_null, runner_up, z, null_scores_accepted)."""
    from dataclasses import replace
    from . import closed_set as cs
    W, H = canvas
    keys = [p.key] + [f"{p.key}|decoy{i}" for i in range(n_decoy_keys + extra_null_keys)]
    dets = [Detector(replace(p, key=k), weighting=weighting) for k in keys]
    info = video_io.probe(path)
    scale = None if (info["width"], info["height"]) == (W, H) else (W, H)
    for i, (y, _, _) in enumerate(video_io.read_frames(path, scale_to=scale)):
        coefs = dets[0].coefs_for(y)
        for d in dets:
            d.update_coefs(coefs, i)
    zs = [d.result().z for d in dets]
    sigma = cs.calibrated_sigma(zs[1:1 + n_decoy_keys])
    cb = cs.codebook(ids)
    out = cs.identify(zs[0], cb, ids, alpha, sigma)
    out["sigma_null"] = sigma
    out["z"] = [round(float(v), 2) for v in zs[0]]
    thr = out["threshold"]
    out["null_accepts"] = int(sum(1 for z in zs[1 + n_decoy_keys:] if float((cb @ np.asarray(z, dtype=np.float32)).max()) > thr))
    out["null_tests"] = extra_null_keys
    return out
