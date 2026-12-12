"""Geometry synchronisation (pilot constellation) and Watson/tile layout options on synthetic frames. Local H1/H2-style only."""
import numpy as np
from reelmind_chip import geometry as G, payload
from reelmind_chip.spec import Params, Layout
from reelmind_chip.embedder import embed_frame
from reelmind_chip.detector import Detector
from tests.test_marker import textured_frame

W, H = 640, 384


def _marked_frames(n=6, key="geo", amp=1.8):
    out = []
    for i in range(n):
        y = textured_frame(i, W, H)
        out.append(np.clip(np.rint(G.embed_pilots(y.astype(np.float32), y, key, amp, 12)), 0, 255).astype(np.uint8))
    return out


def test_constellation_is_deterministic_separated_and_key_dependent():
    (a, pa), (b, pb), (c, _) = G.pilot_constellation("k", 12), G.pilot_constellation("k", 12), G.pilot_constellation("k2", 12)
    assert np.allclose(a, b) and np.allclose(pa, pb) and not np.allclose(a, c)
    r = np.linalg.norm(a, axis=1)
    assert r.min() >= 0.075 - 1e-9 and r.max() <= 0.26 + 1e-9
    d = np.linalg.norm(a[:, None] - a[None], axis=2) + np.eye(len(a))
    assert d.min() >= 0.03 - 1e-9


def test_estimate_identity_and_dihedral_and_resampler():
    frames = _marked_frames()
    cases = {"identity": (lambda f: f, np.eye(2), (0, 0)),
             "hflip": (lambda f: f[:, ::-1], np.diag([-1.0, 1.0]), (W - 1, 0)),
             "rot180": (lambda f: f[::-1, ::-1], np.diag([-1.0, -1.0]), (W - 1, H - 1))}
    for name, (fn, A_true, t_true) in cases.items():
        recv = [np.ascontiguousarray(fn(f)) for f in frames]
        mf, _ = G.mean_frame(recv)
        est = G.estimate(mf, "geo", (W, H), 12)
        assert est is not None, name
        cand = est                                                  # the primary hypothesis must already be right for these clean cases
        assert np.allclose(cand["A"], A_true, atol=0.02), (name, cand["A"])
        assert np.allclose(cand["t"], t_true, atol=1.0), (name, cand["t"])
        back = G.Resampler(np.asarray(cand["A"]), np.asarray(cand["t"]), (H, W), recv[0].shape).apply(recv[0])
        inner = (slice(8, -8), slice(8, -8))
        assert np.abs(back[inner].astype(int) - frames[0][inner].astype(int)).mean() < 2.0, name


def test_no_pilots_means_no_confident_sync():
    frames = [textured_frame(i, W, H) for i in range(6)]
    mf, _ = G.mean_frame(frames)
    est = G.estimate(mf, "geo", (W, H), 12)
    assert est is None or est.get("inliers", 0) < 8


def test_watson_embedding_roundtrip_and_amp_cap():
    p = Params(method="ss", strength=3.0, width=320, height=192, key="w", perc="watson", amp_cap=6.0)
    bits = payload.pack(2024)
    det = Detector(p)
    for i in range(24):
        y = textured_frame(i % 3, 320, 192)
        det.update(embed_frame(y, bits, p, i), i)
    r = det.result()
    assert r.crc_ok and r.content_id == 2024


def test_tile_layout_is_periodic():
    p = Params(method="ss", strength=3.0, width=W, height=H, key="t", tile=(17, 13))
    lay = Layout.get(p) if hasattr(Layout, "get") else Layout(p)
    bi, sg = np.asarray(lay.bit_idx), np.asarray(lay.signs)
    assert bi.shape[0] >= 26 and bi.shape[1] >= 34
    assert np.array_equal(bi[:13, :17], bi[13:26, :17]) and np.array_equal(bi[:13, :17], bi[:13, 17:34])
    assert np.array_equal(sg[:13, :17], sg[13:26, :17]) and np.array_equal(sg[:13, :17], sg[:13, 17:34])
    q = Params(method="ss", strength=3.0, width=W, height=H, key="t")
    bq = np.asarray((Layout.get(q) if hasattr(Layout, "get") else Layout(q)).bit_idx)
    assert not np.array_equal(bq[:13, :17], bq[13:26, :17])        # the default layout is not periodic


def test_estimate_subpixel_translation_ranks_candidates_by_refined_coherence():
    """EXP-046: the translation score is sampled on an integer grid, so a true peak between grid points can be outranked by a spurious lattice point
    unless many maxima are refined; the returned candidates must be ordered by refined coherence and the best one must be the true shift."""
    frames = _marked_frames()
    shift = 0.45
    rs = G.Resampler(np.eye(2), np.array([shift, shift]), (H, W), frames[0].shape)       # received(x') = marked(x' + shift): canonical x sits at x' = x - shift
    recv = [rs.apply(f) for f in frames]
    mf, _ = G.mean_frame(recv)
    est = G.estimate(mf, "geo", (W, H), 12)
    assert est is not None
    coh = [c["coherence"] for c in est["cands"]]
    assert coh == sorted(coh, reverse=True)
    assert np.allclose(est["A"], np.eye(2), atol=0.02) and np.allclose(est["t"], [-shift, -shift], atol=0.35), (est["A"], est["t"])
    assert est["coherence"] > 0.9
