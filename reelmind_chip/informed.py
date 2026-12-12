"""Informed (host-aware) embedding for the spread-spectrum marker: the embedder knows the host, so it can compute, for every coded symbol k, how much the
HOST ALONE already pushes the detector statistic towards (+) or against (-) the transmitted sign (z_host_k, from the same detector run on the unmarked
frames), and give each symbol an amplitude gain g_k = clip(kappa - b_k * z_host_k / m, gmin, gmax), renormalised to mean(g^2) = 1 (equal total energy).
Symbols the host works against get more energy, symbols it already favours get less. This is a per-symbol version of the 'improved spread spectrum'
idea (Malvar & Florencio); it can only help to the extent that host interference, not codec noise, limits the detector (the literature scan expects ~0
gain when codec noise dominates) - EXP-038 measures it. b_k = +1 for coded bit 1, -1 for coded bit 0 (detector convention z > 0 favours bit 1)."""
import numpy as np
from . import fec, video_io
from .detector import Detector


def host_symbol_z(unmarked_path, p, max_frames=None, start=None, duration=None):
    d = Detector(p)
    for i, (y, _, _) in enumerate(video_io.read_frames(unmarked_path, start, duration)):
        if max_frames is not None and i >= max_frames:
            break
        d.update(y, i)
    return np.asarray(d.result().z, dtype=np.float64)


def signal_scale(z_marked, z_host, coded_pm1):
    """Mean per-symbol detector response of the marker itself (z with marker minus z of the host alone, projected on the sent sign)."""
    return float(np.mean(coded_pm1 * (np.asarray(z_marked) - np.asarray(z_host))))


def symbol_gains(coded_pm1, z_host, m, kappa=1.0, gmin=0.4, gmax=2.5):
    g = np.clip(kappa - coded_pm1 * np.asarray(z_host) / max(m, 1e-9), gmin, gmax)
    return g / np.sqrt(np.mean(g ** 2))


def coded_pm1(bits48):
    return 2.0 * fec.encode(np.asarray(bits48, dtype=np.int8)).astype(np.float64) - 1.0
