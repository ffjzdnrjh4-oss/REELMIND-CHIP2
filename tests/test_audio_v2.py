"""Audio marker v2: embedding identical to v1 at beta=0; whitened STFT detector; sync under delay; decoy-key null scale; wrong key."""
import numpy as np
from reelmind_chip import audio_marker as am, audio_v2 as a2, payload, closed_set as cs

FS = 16000


def _host(secs=13, seed=0):
    rng = np.random.default_rng(seed); t = np.arange(int(secs * FS)) / FS
    x = (0.3 * np.sin(2 * np.pi * 220 * t) * (1 + 0.5 * np.sin(2 * np.pi * 0.7 * t)) + 0.15 * np.sin(2 * np.pi * 1330 * t)
         + 0.1 * np.sin(2 * np.pi * 2210 * t) + 0.02 * rng.standard_normal(len(t)))
    return x.astype(np.float32)


def test_embed_identical_to_v1_when_flat():
    x = _host(); bits = payload.pack(99)
    assert np.allclose(am.embed(x, FS, bits, "k", -30.0), a2.embed(x, FS, bits, "k", -30.0, 0.0), atol=1e-6)


def test_whitened_detector_recovers_below_v1_working_level():
    x = _host(); bits = payload.pack(424242)
    y = a2.embed(x, FS, bits, "wk", -40.0)
    z, lag, sc = a2.symbol_stats(y, FS, "wk", 0.0, True)
    b, ok, cid = a2.decode_z(z)
    assert ok and cid == 424242 and lag == 0


def test_delay_and_wrong_key_and_unmarked():
    x = _host(); bits = payload.pack(5)
    y = np.concatenate([np.zeros(int(0.45 * FS), np.float32), a2.embed(x, FS, bits, "wk", -34.0)])
    z, lag, sc = a2.symbol_stats(y, FS, "wk", 0.0, True, max_lag_s=1.0)
    assert abs(lag - int(0.45 * FS)) <= 2 and a2.decode_z(z)[1]
    zw, _, _ = a2.symbol_stats(y, FS, "other", 0.0, True, max_lag_s=1.0)
    assert not a2.decode_z(zw)[1]
    zu, _, _ = a2.symbol_stats(x, FS, "wk", 0.0, True)
    assert not a2.decode_z(zu)[1]


def test_decoy_key_null_scale_near_one_and_closed_set():
    x = _host(); bits = payload.pack(31)
    y = a2.embed(x, FS, bits, "ck", -36.0)
    z, lag, sc, zd = a2.symbol_stats(y, FS, "ck", 0.0, True, decoy_keys=[f"ck|decoy{i}" for i in range(6)])
    sigma = cs.calibrated_sigma(zd)
    assert 0.5 < sigma < 1.8
    ids = [31] + list(range(1000, 1999)); r = cs.identify(z, cs.codebook(ids), ids, 1e-3, sigma)
    assert r["accepted"] and r["id"] == 31


def test_shaped_embedding_roundtrip_and_power_preserved():
    x = _host(); bits = payload.pack(77)
    y0 = a2.embed(x, FS, bits, "sk", -28.0, 0.0); y1 = a2.embed(x, FS, bits, "sk", -28.0, 0.7)
    e0 = float(np.sum((y0 - x) ** 2)); e1 = float(np.sum((y1 - x) ** 2))
    assert 0.5 < e1 / e0 < 2.0
    z, lag, sc = a2.symbol_stats(y1, FS, "sk", 0.7, True)
    assert a2.decode_z(z)[1]


def test_autotune_level_finds_low_level_for_tonal_host_and_flags_noise_host():
    from reelmind_chip import payload
    fs = 48000; n = int(11 * fs); t = np.arange(n) / fs
    tonal = 0.2 * (np.sin(2 * np.pi * 220 * t) + 0.5 * np.sin(2 * np.pi * 330 * t + 1.0)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.3 * t) ** 2)
    bits = payload.pack(2468)
    r = a2.autotune_level(tonal, fs, bits, "tune-key", levels=[-56, -44, -32], panel=("aac64",), margin_db=4.0)
    assert r["suitable"] and r["found"] <= -32 and r["level"] == min(r["found"] + 4.0, -32)
    noise = np.random.default_rng(3).standard_normal(n) * 0.1
    r2 = a2.autotune_level(noise, fs, bits, "tune-key", levels=[-64, -56], panel=("aac64",))
    assert (not r2["suitable"]) and r2["level"] == -56.0 and r2["found"] is None


def test_trimmed_first_copy_is_found_by_the_default_wide_lag_search():
    """EXP-044: two copies written from 0.5 s, the first 3 s cut off (the start of copy 1 is lost): the second copy sits 7.9 s into the file, outside the former +-2 s window."""
    x = _host(secs=24, seed=3); bits = payload.pack(2024)
    y = a2.embed(x, FS, bits, "wide", -34.0, 0.0, start=int(0.5 * FS), repeats=2)[int(3.0 * FS):]
    z, lag, sc = a2.symbol_stats(y, FS, "wide", 0.0, True)
    b, ok, cid = a2.decode_z(z)
    assert ok and cid == 2024 and lag > int(2.0 * FS)
    zn, _, _ = a2.symbol_stats(y, FS, "wide", 0.0, True, max_lag_s=2.0)
    assert zn is None or not a2.decode_z(zn)[1]
    zw, _, _ = a2.symbol_stats(y, FS, "wrong-key", 0.0, True)
    assert zw is None or not a2.decode_z(zw)[1]


def test_rate_scan_decodes_time_scaled_audio_that_the_single_lag_detector_misses():
    """Plain-resampling retime by 0.07 % (end-of-layout drift ~ 7 ms): the fixed-lag detector fails, the rate scan recovers the id and the time scale."""
    from reelmind_chip import audio_rate as ar
    x = _host(); bits = payload.pack(777)
    y = a2.embed(x, FS, bits, "rk", -34.0).astype(np.float64)
    r = 1.0007
    y_rec = np.interp(np.arange(int((len(y) - 1) / r)) * r, np.arange(len(y)), y)            # y_rec[m] = y[m r]
    z0, _, _ = a2.symbol_stats(y_rec, FS, "rk", 0.0, True)
    ok0 = z0 is not None and a2.decode_z(z0)[1] and a2.decode_z(z0)[2] == 777
    assert not ok0
    z, lag, eps, M = ar.symbol_stats_rate(y_rec, FS, "rk")
    b, ok, cid = a2.decode_z(z)
    assert ok and cid == 777 and abs(eps - (1 / r - 1)) < 4e-5


def test_rate_scan_does_not_decode_unmarked_or_wrong_key():
    from reelmind_chip import audio_rate as ar
    x = _host(); bits = payload.pack(778)
    for sig, key in ((x, "rk"), (a2.embed(x, FS, bits, "rk-other", -34.0), "rk")):
        z, lag, eps, M = ar.symbol_stats_rate(sig.astype(np.float64), FS, key)
        assert z is None or not a2.decode_z(z)[1]


def test_rate_scan_on_a_file_barely_longer_than_the_layout():
    """Regression: a stretched layout must still fit; the lag window used to run past the end of a short file and the scan returned no candidate at all."""
    from reelmind_chip import audio_rate as ar
    x = _host(secs=11.9); bits = payload.pack(779)
    y = a2.embed(x, FS, bits, "rk", -34.0).astype(np.float64)
    r = 1.0006
    y_rec = np.interp(np.arange(int((len(y) - 1) / r)) * r, np.arange(len(y)), y)
    z, lag, eps, M = ar.symbol_stats_rate(y_rec, FS, "rk")
    assert z is not None
    b, ok, cid = a2.decode_z(z)
    assert ok and cid == 779
