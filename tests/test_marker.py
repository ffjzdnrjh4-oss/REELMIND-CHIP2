"""Contract tests for the REELMIND CHIP marker prototype (local engineering evidence only, H0-H2).
Synthetic frames only; no platform behaviour is tested or implied."""
import numpy as np
import pytest

from reelmind_chip import payload, dct
from reelmind_chip.spec import Params, Layout

W, H = 320, 192


def textured_frame(seed, w=W, h=H):
    rng = np.random.default_rng(seed)
    base = rng.normal(128, 25, (h, w))
    # smooth + texture so blocks have realistic activity
    k = np.ones(5) / 5
    base = np.apply_along_axis(lambda r: np.convolve(r, k, "same"), 1, base)
    base = np.apply_along_axis(lambda c: np.convolve(c, k, "same"), 0, base)
    return np.clip(base * 2.2 - 140 + rng.normal(0, 6, (h, w)), 0, 255).astype(np.uint8)


# ---- payload ---------------------------------------------------------------
def test_payload_roundtrip_and_crc_detects_flip():
    bits = payload.pack(123456)
    u = payload.unpack(bits)
    assert u == {"version": 1, "content_id": 123456, "crc_ok": True}
    bad = bits.copy(); bad[10] ^= 1
    assert payload.unpack(bad)["crc_ok"] is False
    with pytest.raises(ValueError):
        payload.pack(1 << 28)


# ---- DCT -------------------------------------------------------------------
def test_dct_is_orthonormal_and_invertible():
    assert np.allclose(dct.C @ dct.C.T, np.eye(8), atol=1e-12)
    y = textured_frame(1).astype(np.float64)
    blocks = dct.to_blocks(y)
    assert np.allclose(dct.from_blocks(dct.idct_blocks(dct.dct_blocks(blocks))), y, atol=1e-9)


def test_dct_matches_direct_formula_for_one_block():
    b = np.random.default_rng(0).normal(size=(8, 8))
    c = dct.dct_blocks(b[None, None])[0, 0]
    u, v = 2, 3
    ref = sum(b[x, y] * np.cos((2 * x + 1) * u * np.pi / 16) * np.cos((2 * y + 1) * v * np.pi / 16)
              for x in range(8) for y in range(8)) * ((np.sqrt(1 / 8) if u == 0 else 0.5) * (np.sqrt(1 / 8) if v == 0 else 0.5))
    assert abs(c[u, v] - ref) < 1e-9


# ---- layout ----------------------------------------------------------------
def test_layout_deterministic_balanced_and_key_dependent():
    p = Params(width=W, height=H, key="k1")
    a, b = Layout(p), Layout(p)
    assert np.array_equal(a.bit_idx, b.bit_idx) and np.array_equal(a.signs, b.signs)
    counts = np.bincount(a.bit_idx.ravel(), minlength=48)
    assert counts.max() - counts.min() <= 1
    c = Layout(Params(width=W, height=H, key="k2"))
    assert not np.array_equal(a.signs, c.signs)


# ---- embed / detect (no codec): H0 -------------------------------------------
@pytest.mark.parametrize("method,strength,n_pos", [("ss", 2.0, 10), ("qim", 8.0, 4)])
def test_clean_roundtrip_recovers_payload(method, strength, n_pos):
    from reelmind_chip.embedder import embed_frame
    from reelmind_chip.detector import Detector
    p = Params(method=method, strength=strength, n_pos=n_pos, width=W, height=H, key="roundtrip")
    bits = payload.pack(987654)
    det = Detector(p)
    for f in range(4):
        y = textured_frame(f)
        det.update(embed_frame(y, bits, p, f), f)
    r = det.result()
    assert r.crc_ok and r.version == 1 and r.content_id == 987654
    assert np.array_equal(r.bits, bits)


@pytest.mark.parametrize("method,strength,n_pos", [("ss", 2.0, 10), ("qim", 8.0, 4)])
def test_controls_no_marker_and_wrong_key_are_not_detected(method, strength, n_pos):
    from reelmind_chip.embedder import embed_frame
    from reelmind_chip.detector import Detector
    p = Params(method=method, strength=strength, n_pos=n_pos, width=W, height=H, key="right")
    bits = payload.pack(42)
    unmarked, wrongkey = Detector(p), Detector(Params(method=method, strength=strength, n_pos=n_pos, width=W, height=H, key="wrong"))
    for f in range(4):
        y = textured_frame(f)
        unmarked.update(y, f)
        wrongkey.update(embed_frame(y, bits, p, f), f)
    for d in (unmarked, wrongkey):
        r = d.result()
        assert not (r.crc_ok and r.version == 1), "control must not decode a valid payload"


def test_embedding_distortion_is_small_and_masking_changes_it():
    from reelmind_chip.embedder import embed_frame
    bits = payload.pack(7)
    y = textured_frame(3)
    p = Params(width=W, height=H, strength=2.0)
    out = embed_frame(y, bits, p, 0)
    assert out.dtype == np.uint8 and out.shape == y.shape
    mse = np.mean((out.astype(float) - y) ** 2)
    assert 0 < mse < 4.0
    assert not np.array_equal(out, embed_frame(y, bits, Params(width=W, height=H, strength=2.0, masking=False), 0))


def test_detector_is_independent_module():
    """Detector must not import the embedder (independent decoder); they share only spec/payload/dct."""
    import ast
    import reelmind_chip.detector as d
    tree = ast.parse(open(d.__file__).read())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported |= {(node.module or "")} | {a.name for a in node.names}
    assert not any("embedder" in m for m in imported), imported


def test_detector_finds_crop_offset_by_grid_search():
    from reelmind_chip.embedder import embed_frame
    from reelmind_chip.detector import Detector, search_alignment
    p = Params(width=W, height=H, strength=3.0, key="crop")
    bits = payload.pack(99)
    frames = [embed_frame(textured_frame(f), bits, p, f) for f in range(3)]
    ox, oy = 11, 5                                   # crop 11 px from left, 5 px from top
    cropped = [fr[oy:oy + 176, ox:ox + 304] for fr in frames]
    phase, shift = search_alignment(p, cropped[:2], max_shift=2)
    det = Detector(p)
    for i, fr in enumerate(cropped):
        det.update(fr, i, phase=phase, shift=shift)
    r = det.result()
    assert r.crc_ok and r.content_id == 99
