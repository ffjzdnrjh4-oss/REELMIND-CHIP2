"""Orthonormal 8x8 block DCT-II on a luma plane using only numpy."""
import numpy as np

N = 8
_k = np.arange(N)
C = np.sqrt(2.0 / N) * np.cos(np.pi * (2 * _k[None, :] + 1) * _k[:, None] / (2 * N))
C[0, :] = np.sqrt(1.0 / N)


def to_blocks(y, h=None, w=None):
    h = y.shape[0] if h is None else h
    w = y.shape[1] if w is None else w
    return y[:h, :w].reshape(h // N, N, w // N, N).transpose(0, 2, 1, 3)


def from_blocks(b):
    nby, nbx = b.shape[:2]
    return b.transpose(0, 2, 1, 3).reshape(nby * N, nbx * N)


def dct_blocks(blocks):
    return C @ blocks @ C.T


def idct_blocks(coefs):
    return C.T @ coefs @ C
