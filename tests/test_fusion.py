import numpy as np
from reelmind_chip import fusion, payload, closed_set as cs, fec


def _sym(cid):
    return cs.codebook([cid])[0].astype(np.float64)


def test_weight_zero_for_pure_noise_and_positive_for_signal():
    rng = np.random.default_rng(0)
    assert fusion.weight(rng.normal(0, 1.0, 108), 1.0) < 0.5
    c = _sym(1234)
    assert fusion.weight(2.0 * c + rng.normal(0, 1.0, 108), 1.0) > 1.5


def test_two_weak_modalities_decode_jointly_where_neither_does_alone():
    """Each modality at ~ -1 dB symbol SNR is below the single-modality Viterbi threshold on most seeds; MRC (+3 dB) recovers more."""
    cid = 777001; c = _sym(cid); n_single = n_joint = 0; trials = 60
    for s in range(trials):
        rng = np.random.default_rng(100 + s)
        zv = 0.62 * c + rng.normal(0, 1.0, 108); za = 0.62 * c + rng.normal(0, 1.0, 108)
        ok_v = bool(payload.unpack(fec.decode_soft(-zv))["crc_ok"]); ok_a = bool(payload.unpack(fec.decode_soft(-za))["crc_ok"])
        _, ok, got, _ = fusion.decode_blind([zv, za], [1.0, 1.0])
        n_single += int(ok_v or ok_a); n_joint += int(ok and got == cid)
    assert n_joint > n_single


def test_missing_or_signalless_modality_does_not_hurt():
    cid = 42; c = _sym(cid); rng = np.random.default_rng(5)
    zv = 3.0 * c + rng.normal(0, 1.0, 108)
    bits, ok, got, ws = fusion.decode_blind([zv, None], [1.0, 1.0])
    assert ok and got == cid and ws[1] == 0.0
    za = rng.normal(0, 1.0, 108)
    _, ok2, got2, _ = fusion.decode_blind([zv, za], [1.0, 1.0])
    assert ok2 and got2 == cid


def test_null_false_acceptance_calibrated():
    ids = list(range(5000, 5300)); cb = cs.codebook(ids); rng = np.random.default_rng(9); acc = 0; T = 300
    for _ in range(T):
        zs = [rng.normal(0, 1.6, 108), rng.normal(0, 1.0, 108)]
        r = fusion.identify(zs, [1.6, 1.0], cb, ids, alpha=1e-2)
        acc += int(r["accepted"])
    assert acc <= 8      # alpha = 1e-2 family-wise over 300 candidates, 300 trials: expect <= 3, allow slack
