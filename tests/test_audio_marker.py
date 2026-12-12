import numpy as np
from reelmind_chip import audio_marker as am, payload

FS = 16000


def _host(secs=14, seed=0):
    rng = np.random.default_rng(seed); t = np.arange(int(secs * FS)) / FS
    x = 0.25 * np.sin(2 * np.pi * 220 * t) * (1 + 0.5 * np.sin(2 * np.pi * 0.7 * t)) + 0.1 * np.sin(2 * np.pi * 1330 * t) + 0.03 * rng.standard_normal(len(t))
    return x.astype(np.float32)


def test_roundtrip_with_offset_and_wrong_key():
    x = _host(); bits = payload.pack(123456)
    y = am.embed(x, FS, bits, "ak", strength_db=-14.0, start=int(0.4 * FS))
    r = am.detect(y, FS, "ak", expected_start=0)
    assert r["detected"] and r["content_id"] == 123456 and abs(r["lag"] - int(0.4 * FS)) <= 2
    assert not am.detect(y, FS, "other", expected_start=0)["detected"]
    assert not am.detect(x, FS, "ak", expected_start=0)["detected"]


def test_too_short_signal_is_refused():
    import pytest
    with pytest.raises(ValueError):
        am.embed(_host(3), FS, payload.pack(1), "k")


def test_snr_reasonable():
    x = _host(); y = am.embed(x, FS, payload.pack(5), "k", strength_db=-20.0)
    assert 10.0 < am.snr_db(x, y) < 40.0
