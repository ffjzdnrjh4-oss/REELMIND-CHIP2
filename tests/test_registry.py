import numpy as np
import pytest
from reelmind_chip.registry import Registry


def _sig(seed, n=40):
    return np.random.default_rng(seed).integers(0, 2, (n, 63), dtype=np.uint8)


def test_match_noise_offset_and_reject(tmp_path):
    reg = Registry()
    for i in range(1, 6):
        reg.add(i * 1000, _sig(i))
    rng = np.random.default_rng(0)
    q = _sig(3).copy()
    q[rng.random(q.shape) < 0.05] ^= 1                    # 5 % bit flips (re-encode noise)
    r = reg.match(q[2:])                                  # also start 2 samples late
    assert r["accepted"] and r["id"] == 3000 and r["margin"] > 0.2
    assert not reg.match(_sig(99))["accepted"]            # unregistered content is not matched
    p = str(tmp_path / "reg.json"); reg.save(p)
    assert Registry.load(p).match(_sig(2))["id"] == 2000


def test_id_validation_and_duplicates():
    reg = Registry()
    reg.add(5, _sig(1))
    with pytest.raises(ValueError):
        reg.add(5, _sig(2))
    with pytest.raises(ValueError):
        reg.add(1 << 28, _sig(2))
    assert Registry().match(_sig(1))["id"] is None
