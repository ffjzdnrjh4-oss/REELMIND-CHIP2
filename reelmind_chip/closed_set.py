"""Closed-set (codebook) detection: instead of blindly decoding 48 bits, correlate the per-symbol statistics z (from the video or audio detector)
with the coded symbol sequences of a KNOWN list of candidate ids (the creator's own registry). For a fixed codebook this is the maximum-likelihood
rule under a Gaussian model; its false-alarm control is the maximum null correlation over the N candidates (a Bonferroni/extreme-value threshold)
instead of the 2^32 words a blind decoder must exclude. Convention: z > 0 favours coded bit 1 (symbol +1), as in detector.Detector."""
import numpy as np
from math import erfc, sqrt
from . import fec, payload

_G = None


def _gen_matrix():
    """GF(2) generator matrix of the (linear) convolutional encoder: coded = bits @ G mod 2, shape (48, 108)."""
    global _G
    if _G is None:
        _G = np.stack([fec.encode(np.eye(payload.NBITS, dtype=np.int8)[i]) for i in range(payload.NBITS)]).astype(np.int64)
    return _G


def codebook(ids):
    """Return (N, 108) float array of +/-1 coded symbols for the given 28-bit content ids."""
    B = np.stack([payload.pack(int(i)) for i in ids]).astype(np.int64)
    coded = (B @ _gen_matrix()) % 2
    return (2.0 * coded - 1.0).astype(np.float32)


def scores(z, cb):
    return cb @ np.asarray(z, dtype=np.float32)


def null_threshold(n_candidates, alpha=1e-3, n_symbols=108, sigma_z=1.0):
    """Score threshold with family-wise false-alarm <= alpha over n_candidates independent Gaussian nulls (Bonferroni, upper bound)."""
    from statistics import NormalDist
    return sigma_z * sqrt(n_symbols) * NormalDist().inv_cdf(1.0 - alpha / (2.0 * n_candidates) * 2.0) if n_candidates > 0 else 0.0


def identify(z, cb, ids, alpha=1e-3, sigma_z=1.0):
    """Best candidate and whether its correlation clears the extreme-value threshold. Returns dict(id, score, threshold, accepted, runner_up)."""
    s = scores(z, cb)
    j = int(np.argmax(s))
    thr = null_threshold(len(ids), alpha, cb.shape[1], sigma_z)
    srt = np.sort(s)
    return {"id": int(ids[j]), "score": float(s[j]), "threshold": float(thr), "accepted": bool(s[j] > thr), "runner_up": float(srt[-2]) if len(s) > 1 else None}
