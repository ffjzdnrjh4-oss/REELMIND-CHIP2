"""Joint multimodal soft-decision decoding (audio + video carry the SAME 108-symbol FEC codeword).

Both the video detector (detector.Detector) and the audio detector (audio_v2.symbol_stats) return a length-108 vector z of per-coded-symbol
statistics with the same sign convention (z > 0 favours coded bit 1) and the same payload/FEC. Under a Gaussian model
z_i,k = mu_i * c_k + sigma_i * n_k  (c_k = +/-1 coded symbol, n_k ~ N(0,1)),
the log-likelihood ratio of symbol k is  2 * sum_i mu_i z_i,k / sigma_i^2  (maximal-ratio combining). sigma_i is the per-file null scale
(decoy-key decodes of the same file; ~1 for the whitened audio detector); mu_i is estimated blindly by the second moment,
mu_i^2 = max(mean(z_i^2) - sigma_i^2, 0), so a modality that carries no marker gets weight ~0 and does not hurt.

This is a LAB decoding aid. It says nothing about whether any platform reads either channel.
"""
import numpy as np
from . import fec, payload, closed_set as cs


def weight(z, sigma):
    """MRC weight mu_hat / sigma^2 for one modality (0 when the modality shows no excess energy over its null)."""
    z = np.asarray(z, dtype=np.float64)
    mu2 = max(float(np.mean(z ** 2)) - sigma ** 2, 0.0)
    return float(np.sqrt(mu2)) / (sigma ** 2)


def combine(zs, sigmas):
    """Fuse per-modality z vectors (None entries skipped). Returns (z_fused, sigma_fused, weights); sigma_fused is the null std of each
    fused element given the weights. If every modality is missing or has weight 0, returns (zeros, 1.0, weights)."""
    zs = [None if z is None else np.asarray(z, dtype=np.float64) for z in zs]
    ws = [0.0 if z is None else weight(z, s) for z, s in zip(zs, sigmas)]
    n = next((len(z) for z in zs if z is not None), 108)
    zf = np.zeros(n)
    var = 0.0
    for z, w, s in zip(zs, ws, sigmas):
        if z is not None and w > 0:
            zf += w * z
            var += (w * s) ** 2
    return zf, float(np.sqrt(var)) if var > 0 else 1.0, ws


def decode_blind(zs, sigmas):
    """Blind joint Viterbi decode. Returns (bits, crc_and_version_ok, content_id, weights)."""
    zf, _, ws = combine(zs, sigmas)
    bits = fec.decode_soft(-zf)
    u = payload.unpack(bits)
    return bits, bool(u["crc_ok"] and u["version"] == payload.VERSION), int(u["content_id"]), ws


def identify(zs, sigmas, cb, ids, alpha=1e-3):
    """Closed-set identification on the fused statistic with the fused per-file null scale. Returns closed_set.identify's dict + weights."""
    zf, sf, ws = combine(zs, sigmas)
    out = cs.identify(zf, cb, ids, alpha, sf)
    out["weights"] = ws
    return out
