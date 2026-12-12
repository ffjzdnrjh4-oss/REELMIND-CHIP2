"""Marker encoder: embeds the 48 payload bits into the luma plane in the block-DCT domain.
Methods: "ss" (additive spread spectrum, optional activity masking) and "qim" (dithered quantisation index modulation)."""
import numpy as np
from . import dct, fec
from .spec import Params, Layout, positions

_LAYOUT_CACHE = {}


def get_layout(p: Params) -> Layout:
    key = (p.key, p.width, p.height, p.strength if p.method == "qim" else 0.0, p.nbits, p.tile)
    lay = _LAYOUT_CACHE.get(key)
    if lay is None:
        lay = _LAYOUT_CACHE[key] = Layout(p)
    return lay


def embed_frame(y, bits, p: Params, frame_idx=0, symbol_gain=None):
    """y: uint8 luma (height x width) -> uint8 luma with marker. Frame size must equal p.height x p.width.
    symbol_gain (optional, length = number of coded symbols): per-symbol amplitude multipliers (informed embedding, informed.py)."""
    assert y.shape == (p.height, p.width), "frame must match the canonical canvas"
    lay = get_layout(p)
    bits = np.asarray(bits, dtype=np.int8)
    if p.fec and bits.shape[0] != p.nbits:
        bits = fec.encode(bits)
    blocks = dct.to_blocks(y.astype(np.float32))
    coefs = dct.dct_blocks(blocks)
    b = bits[lay.bit_idx]                                          # (nby,nbx) bit value per block
    if p.method == "ss" and p.perc == "watson":
        from .perceptual import watson_mask
        mk = watson_mask(coefs)
        pos = positions(p)
        amp = np.stack([p.strength * mk[:, :, u, v] for (u, v) in pos], axis=-1)
        amp = np.minimum(amp, p.amp_cap).astype(np.float32)
        sgn = (2 * b - 1).astype(np.float32)[..., None] * lay.tsign(frame_idx)
        delta = amp * sgn * lay.signs[..., : p.n_pos]
        for j, (u, v) in enumerate(pos):
            coefs[:, :, u, v] += delta[:, :, j]
    elif p.method == "ss":
        gain = 1.0
        if p.masking:
            gain = np.clip(blocks.reshape(blocks.shape[0], blocks.shape[1], -1).std(axis=2) / p.mask_ref, p.mask_floor, 2.0)
            gain = gain[..., None]
        sgn = (2 * b - 1).astype(np.float32)[..., None] * lay.tsign(frame_idx)
        delta = p.strength * gain * sgn * lay.signs[..., : p.n_pos]
        if symbol_gain is not None:
            delta = delta * np.asarray(symbol_gain, dtype=np.float32)[lay.bit_idx][..., None]
        for j, (u, v) in enumerate(positions(p)):
            coefs[:, :, u, v] += delta[:, :, j]
    elif p.method == "qim":
        step = p.strength
        for j, (u, v) in enumerate(positions(p)):
            off = lay.dither[:, :, j] + b * (step / 2.0)
            coefs[:, :, u, v] = step * np.round((coefs[:, :, u, v] - off) / step) + off
    else:
        raise ValueError(p.method)
    out = dct.from_blocks(dct.idct_blocks(coefs))
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)
