import numpy as np
from reelmind_chip import fec, payload


def test_roundtrip_clean():
    rng = np.random.default_rng(1)
    for _ in range(5):
        info = rng.integers(0, 2, 48).astype(np.int8)
        coded = fec.encode(info)
        assert coded.shape == (fec.coded_len(48),) and fec.coded_len(48) == 108
        assert np.array_equal(fec.decode_soft(1.0 - 2.0 * coded), info)      # +1 for bit 0, -1 for bit 1


def test_corrects_scattered_errors():
    rng = np.random.default_rng(2)
    info = rng.integers(0, 2, 48).astype(np.int8)
    coded = fec.encode(info)
    soft = (1.0 - 2.0 * coded)
    for pos in (3, 30, 61, 90):                       # four well-separated hard errors
        soft[pos] *= -1
    assert np.array_equal(fec.decode_soft(soft), info)


def test_soft_beats_hard_at_equal_noise():
    rng = np.random.default_rng(3)
    ok_soft = ok_hard = 0
    for _ in range(60):
        info = rng.integers(0, 2, 48).astype(np.int8)
        s = (1.0 - 2.0 * fec.encode(info)) + rng.normal(0, 1.0, 108)
        ok_soft += np.array_equal(fec.decode_soft(s), info)
        ok_hard += np.array_equal(fec.decode_soft(np.sign(s)), info)
    assert ok_soft >= ok_hard and ok_soft > 30


def test_uncoded_baseline_is_worse_at_same_info_energy():
    """Same energy per info bit: coded symbols carry 1/2 the energy each (sigma scaled by sqrt(2))."""
    rng = np.random.default_rng(4)
    ok_c = ok_u = 0
    for _ in range(80):
        info = rng.integers(0, 2, 48).astype(np.int8)
        sc = (1.0 - 2.0 * fec.encode(info)) + rng.normal(0, np.sqrt(2) * 0.8, 108)
        su = (1.0 - 2.0 * info) + rng.normal(0, 0.8, 48)
        ok_c += np.array_equal(fec.decode_soft(sc), info)
        ok_u += np.array_equal((su < 0).astype(np.int8), info)
    assert ok_c > ok_u


def test_payload_pack_unpack_with_fec_and_crc():
    bits = payload.pack(123456)
    assert payload.unpack(fec.decode_soft(1.0 - 2.0 * fec.encode(bits)))["crc_ok"]


def _frames(n=3, seed=0, w=1280, h=720):
    rng = np.random.default_rng(seed)
    base = rng.normal(90, 25, (h // 8, w // 8)).repeat(8, 0).repeat(8, 1)       # blocky texture
    return [np.clip(base + rng.normal(0, 2, (h, w)), 0, 255).astype(np.uint8) for _ in range(n)]


def test_fec_marker_roundtrip_through_embedder_and_detector():
    from reelmind_chip.spec import Params
    from reelmind_chip.embedder import embed_frame
    from reelmind_chip.detector import Detector
    p = Params(method="ss", strength=6.0, key="k-fec", fec=True)
    assert p.nbits == 108
    bits = payload.pack(987654)
    d = Detector(p)
    for i, y in enumerate(_frames()):
        d.update(embed_frame(y, bits, p, i), i)
    r = d.result()
    assert r.detected and r.content_id == 987654 and r.z.shape == (108,)


def test_fec_wrong_key_not_detected():
    from reelmind_chip.spec import Params
    from reelmind_chip.embedder import embed_frame
    from reelmind_chip.detector import Detector
    p = Params(method="ss", strength=6.0, key="k-fec", fec=True)
    d = Detector(Params(method="ss", strength=6.0, key="other", fec=True))
    for i, y in enumerate(_frames()):
        d.update(embed_frame(y, payload.pack(5), p, i), i)
    assert not d.result().detected


def test_weighted_detector_matches_unweighted_on_clean_frames():
    from reelmind_chip.spec import Params
    from reelmind_chip.embedder import embed_frame
    from reelmind_chip.detector import Detector
    p = Params(method="ss", strength=6.0, key="k-w")
    bits = payload.pack(42)
    for wt in ("none", "inv_e"):
        d = Detector(p, weighting=wt)
        for i, y in enumerate(_frames()):
            d.update(embed_frame(y, bits, p, i), i)
        assert d.result().detected and d.result().content_id == 42


def test_mask_floor_zero_leaves_flat_blocks_untouched():
    from reelmind_chip.spec import Params
    from reelmind_chip.embedder import embed_frame
    y = np.full((720, 1280), 20, dtype=np.uint8)               # perfectly flat frame
    bits = payload.pack(1)
    assert np.array_equal(embed_frame(y, bits, Params(method="ss", strength=8.0, key="k", mask_floor=0.0), 0), y)
    assert not np.array_equal(embed_frame(y, bits, Params(method="ss", strength=8.0, key="k"), 0), y)


def test_vectorised_viterbi_matches_reference_on_noisy_inputs():
    rng = np.random.default_rng(11)
    for _ in range(25):
        info = rng.integers(0, 2, 48).astype(np.int8)
        s = (1.0 - 2.0 * fec.encode(info)) + rng.normal(0, 1.3, 108)
        assert np.array_equal(fec.decode_soft(s), fec._decode_soft_reference(s))
    pure_noise = rng.normal(0, 1, (5, 108))
    batch = fec.decode_soft_batch(pure_noise)
    for k in range(5):
        assert np.array_equal(batch[k], fec._decode_soft_reference(pure_noise[k]))


def test_band_option_roundtrip_and_isolation():
    import numpy as np
    from reelmind_chip import payload
    from reelmind_chip.spec import Params, BANDS
    from reelmind_chip.embedder import embed_frame
    from reelmind_chip.detector import Detector
    assert all(len(v) == 10 for v in BANDS.values())
    rng = np.random.default_rng(5)
    y = np.clip(128 + 30 * np.sin(np.add.outer(np.arange(128), np.arange(192)) / 9.0) + rng.normal(0, 10, (128, 192)), 0, 255).astype(np.uint8)
    bits = payload.pack(99)
    for band in ("mid", "low", "vlow"):
        p = Params(method="ss", strength=12.0, key="bk", width=192, height=128, n_pos=3, masking=True, temporal="static", fec=True, mask_floor=0.35, band=band)
        d = Detector(p)
        for i in range(2):
            d.update(embed_frame(y, bits, p, i), i)
        r = d.result()
        assert r.detected and r.content_id == 99, band
        other = Params(**{**p.__dict__, "band": "mid" if band != "mid" else "low"})
        d2 = Detector(other)
        d2.update(embed_frame(y, bits, p, 0), 0)
        assert not d2.result().detected
