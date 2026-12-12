"""Closed-set (codebook) detection: contract tests on synthetic statistics. Local H0/H2-style only."""
import numpy as np
from reelmind_chip import closed_set as cs, fec, payload


def test_codebook_equals_fec_encode():
    ids = [0, 1, 123456, (1 << 28) - 1]
    cb = cs.codebook(ids)
    assert cb.shape == (4, 108)
    for row, i in zip(cb, ids):
        assert np.array_equal(row, 2.0 * fec.encode(payload.pack(i)) - 1.0)


def test_identify_true_id_and_reject_noise():
    rng = np.random.default_rng(0)
    ids = [7] + [int(v) for v in rng.choice(1 << 28, 999, replace=False)]
    cb = cs.codebook(ids)
    z = 0.5 * cb[0] + rng.standard_normal(108)                     # weak signal: per-symbol SNR -6 dB
    r = cs.identify(z, cb, ids, alpha=1e-3, sigma_z=1.0)
    assert r["accepted"] and r["id"] == 7
    noise = rng.standard_normal(108)
    assert not cs.identify(noise, cb, ids, alpha=1e-3, sigma_z=1.0)["accepted"]


def test_null_threshold_monotone_and_sigma_scales():
    assert cs.null_threshold(10) < cs.null_threshold(1000) < cs.null_threshold(100000)
    assert abs(cs.null_threshold(100, sigma_z=3.0) / cs.null_threshold(100, sigma_z=1.0) - 3.0) < 1e-9
    zs = [np.random.default_rng(i).standard_normal(108) * 2.5 for i in range(6)]
    assert 2.2 < cs.calibrated_sigma(zs) < 2.8


def test_false_alarm_rate_is_bounded_under_calibrated_null():
    rng = np.random.default_rng(1)
    ids = list(range(1000)); cb = cs.codebook(ids); acc = 0
    for _ in range(400):
        acc += cs.identify(rng.standard_normal(108) * 1.7, cb, ids, 1e-2, 1.7)["accepted"]
    assert acc <= 10                                                # alpha 1e-2 -> expect <=4 of 400; generous bound
