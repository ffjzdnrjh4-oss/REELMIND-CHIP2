"""Small shared helpers for experiments: decode a received file with several detector variants in one pass."""
import itertools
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
    stream = (y for y, _, _ in video_io.read_frames(path, scale_to=scale))       # streamed: only the first `search_frames` frames are held (was: every frame of the file)
    head = list(itertools.islice(stream, search_frames))
    if not head:
        raise RuntimeError("no frames decoded")
    phase, shift = search_alignment(p, head, max_shift=max_shift, signed=True)
    d = Detector(p)
    for i, y in enumerate(itertools.chain(head, stream)):
        d.update(y, i, phase, shift)
    r = d.result()
    row = {"detected": r.detected, "mean_abs_z": round(r.mean_abs_z, 3), "phase": phase, "shift": shift}
    if true_bits is not None:
        row["ber"] = metrics.ber(r.bits, true_bits)
        row["exact"] = bool(r.detected and np.array_equal(r.bits, true_bits))
    return row


def decode_closed_set(path, p, canvas, ids, n_decoy_keys=8, alpha=1e-3, extra_null_keys=0, weighting="none", return_decoy_z=False):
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
    r0 = dets[0].result()                                # the true-key detector IS the ordinary blind detector (same Params, same frames): callers need not decode again
    out["blind"] = {"detected": r0.detected, "content_id": int(r0.content_id) if r0.detected else None, "mean_abs_z": float(r0.mean_abs_z), "frames": r0.n_frames}
    thr = out["threshold"]
    out["null_accepts"] = int(sum(1 for z in zs[1 + n_decoy_keys:] if float((cb @ np.asarray(z, dtype=np.float32)).max()) > thr))
    out["null_tests"] = extra_null_keys
    if return_decoy_z:                                    # all decoy-key z vectors (calibration first, then the extra null keys), e.g. for multimodal fusion nulls
        out["decoy_z"] = [np.asarray(z, dtype=np.float64).tolist() for z in zs[1:]]
    return out


def decode_geometric(path, p, canvas, ids=None, K=8, sync_frames=30, n_decoy_keys=8, alpha=1e-3, true_bits=None, method="pilot", extra_null_keys=0, band=(0.075, 0.26)):
    """Blind geometric recovery + decode: the pilot constellation (key-derived) gives x' = A x + t; every frame is resampled onto the canonical
    canvas and decoded with the standard detector. method="pilot" (geometry.py) or "tile" (geometry_tile.py, needs Params.tile).
    If `ids` is given a calibrated closed-set identification is also returned. Returns dict(sync (bool), A, t, detected, exact, mean_abs_z, ...)."""
    from dataclasses import replace
    from . import geometry as G, geometry_tile as GT, closed_set as cs
    W, H = canvas
    info = video_io.probe(path)
    # Memory: the file is never held whole (was a list of every luma frame: ~2 MB per 1080x1920 frame). Pass 1 counts the frames, pass 2 keeps only the
    # frames the synchronisation needs (the sync-frame mean is accumulated on the fly), pass 3 streams every frame through the detectors.
    n_frames = sum(1 for _ in video_io.read_frames(path))
    if n_frames == 0:
        raise RuntimeError("no frames decoded")
    idx = np.linspace(0, n_frames - 1, min(sync_frames, n_frames)).astype(int)
    sidx = np.linspace(0, n_frames - 1, min(4, n_frames)).astype(int)
    want_idx, keep_idx = set(int(i) for i in idx), set(int(i) for i in sidx) | {0}
    kept = {}

    def _sync_stream():
        for i, (y, _, _) in enumerate(video_io.read_frames(path)):
            if i in keep_idx:
                kept[i] = y
            if i in want_idx:
                yield y
    mf, _ = G.mean_frame(_sync_stream())
    frame0_shape = kept[0].shape
    est = G.estimate(mf, p.key, canvas, K, band=band) if method == "pilot" else GT.estimate_tile(mf, p)
    out = {"sync": est is not None}
    if est is None:
        return out
    cands = est.get("cands", [est])
    if len(cands) > 1:                                   # choose among the geometric hypotheses with the payload statistic itself (a handful of frames)
        best = None
        for c in cands:
            rs_c = G.Resampler(c["A"], c["t"], (H, W), frame0_shape)
            dd = Detector(p)
            for i in sidx:
                dd.update(rs_c.apply(kept[int(i)]), int(i))
            sc_ = dd.result().mean_abs_z
            if best is None or sc_ > best[0]:
                best = (sc_, c)
        est = {**est, **best[1]}
        out["n_cands"] = len(cands)
    rs = G.Resampler(est["A"], est["t"], (H, W), frame0_shape)
    keys = [p.key] + [f"{p.key}|decoy{i}" for i in range(n_decoy_keys + extra_null_keys)] if ids is not None else [p.key]
    dets = [Detector(replace(p, key=k)) for k in keys]
    del kept
    for i, (y, _, _) in enumerate(video_io.read_frames(path)):
        coefs = dets[0].coefs_for(rs.apply(y))
        for d in dets:
            d.update_coefs(coefs, i)
    r = dets[0].result()
    out.update({"A": np.asarray(est["A"]).tolist(), "t": np.asarray(est["t"]).tolist(), "detected": r.detected, "content_id": int(r.content_id) if r.detected else None, "mean_abs_z": round(r.mean_abs_z, 3)})
    if true_bits is not None:
        out["exact"] = bool(r.detected and np.array_equal(r.bits, true_bits))
    for k in ("inliers", "coherence", "snr", "quality", "lat_quality"):
        if est.get(k) is not None:                        # "inliers" is None on the constellation-search route (no peak matching took place)
            out[k] = float(est[k])
    if ids is not None:
        zs = [d.result().z for d in dets]
        sigma = cs.calibrated_sigma(zs[1:1 + n_decoy_keys]); cb = cs.codebook(ids)
        c = cs.identify(zs[0], cb, ids, alpha, sigma)
        out.update({"cs_id": c["id"], "cs_score": c["score"], "cs_threshold": c["threshold"], "cs_accepted": c["accepted"], "sigma_null": sigma})
        thr = c["threshold"]
        out["null_accepts"] = int(sum(1 for z in zs[1 + n_decoy_keys:] if float((cb @ np.asarray(z, dtype=np.float32)).max()) > thr)); out["null_tests"] = extra_null_keys
    return out


# ----------------------------------------------------------------------------- dihedral hypotheses without pilots
DIHEDRAL_OPS = ("id", "hflip", "vflip", "rot180", "transpose", "antitranspose", "rot90", "rot270")     # c = op(received); swapping ops need the transposed canvas
_SWAP = {"transpose", "antitranspose", "rot90", "rot270"}


def _dihedral_apply(op, y):
    if op == "id": return y
    if op == "hflip": return y[:, ::-1]
    if op == "vflip": return y[::-1, :]
    if op == "rot180": return y[::-1, ::-1]
    if op == "transpose": return y.T
    if op == "antitranspose": return y[::-1, ::-1].T
    if op == "rot90": return np.rot90(y, 1)
    if op == "rot270": return np.rot90(y, -1)
    raise KeyError(op)


def decode_dihedral(path, p, canvas, ids=None, ops=DIHEDRAL_OPS, n_decoy_keys=8, alpha=1e-3, extra_null_keys=0, aspect_tol=0.06):
    """Pilot-free search over the 8 flips/rotations by 90 degrees (EXP-050). The received file is rescaled to the canvas (or the transposed canvas for the
    swapping operations; hypotheses whose aspect ratio does not match within `aspect_tol` are skipped), every dihedral operation is undone on every
    frame and the ordinary detector runs. Closed set (`ids` given): per-operation null from decoy keys and a Bonferroni-corrected alpha / (operations
    tested); blind: the CRC decision of each operation (the false-positive rate grows with the number of operations). Returns dict(op, detected, content_id,
    mean_abs_z, [cs_id, cs_score, cs_threshold, cs_accepted, null_accepts, null_tests], ops_tested, per_op)."""
    from dataclasses import replace
    from . import closed_set as cs
    W, H = canvas
    info = video_io.probe(path); wr, hr = info["width"], info["height"]
    tested = []
    for op in ops:
        tw, th = (H, W) if op in _SWAP else (W, H)
        if abs((wr / hr) / (tw / th) - 1.0) <= aspect_tol:
            tested.append(op)
    if not tested:
        return {"op": None, "detected": False, "ops_tested": 0, "reason": "no operation matches the aspect ratio"}
    keys = [p.key] + ([f"{p.key}|decoy{i}" for i in range(n_decoy_keys + extra_null_keys)] if ids is not None else [])
    dets = {op: [Detector(replace(p, key=k)) for k in keys] for op in tested}
    for swap in (False, True):
        grp = [op for op in tested if (op in _SWAP) == swap]
        if not grp:
            continue
        for i, (y, _, _) in enumerate(video_io.read_frames(path, scale_to=((H, W) if swap else (W, H)))):
            for op in grp:
                yo = np.ascontiguousarray(_dihedral_apply(op, y))
                coefs = dets[op][0].coefs_for(yo)
                for d in dets[op]:
                    d.update_coefs(coefs, i)
    a_h = alpha / len(tested)
    per_op, best = {}, None
    for op in tested:
        r = dets[op][0].result(); row = {"detected": bool(r.detected), "mean_abs_z": round(float(r.mean_abs_z), 3), "content_id": int(r.content_id) if r.detected else None}
        if ids is not None:
            zs = [d.result().z for d in dets[op]]
            sigma = cs.calibrated_sigma(zs[1:1 + n_decoy_keys]); cb = cs.codebook(ids); c = cs.identify(zs[0], cb, ids, a_h, sigma)
            row.update({"cs_id": c["id"], "cs_score": float(c["score"]), "cs_threshold": float(c["threshold"]), "cs_accepted": bool(c["accepted"])})
            row["null_accepts"] = int(sum(1 for z in zs[1 + n_decoy_keys:] if float((cb @ np.asarray(z, dtype=np.float32)).max()) > c["threshold"])); row["null_tests"] = extra_null_keys
            key_ = (row["cs_accepted"], row["cs_score"] / max(row["cs_threshold"], 1e-9))
        else:
            key_ = (row["detected"], row["mean_abs_z"])
        per_op[op] = row
        if best is None or key_ > best[0]:
            best = (key_, op)
    out = {"op": best[1], "ops_tested": len(tested), "per_op": per_op, **per_op[best[1]]}
    if ids is not None:
        out["null_accepts"] = int(sum(per_op[o]["null_accepts"] for o in tested)); out["null_tests"] = extra_null_keys * len(tested)
    return out
