import numpy as np
from reelmind_chip import signature as S


def _img(seed, h=720, w=1280):
    rng = np.random.default_rng(seed)
    return np.clip(rng.normal(100, 40, (h // 16, w // 16)).repeat(16, 0).repeat(16, 1) + rng.normal(0, 3, (h, w)), 0, 255).astype(np.uint8)


def test_frame_hash_stable_under_noise_and_distinct_across_images():
    a, b = _img(1), _img(2)
    ha = S.frame_hash(a)
    noisy = np.clip(a.astype(int) + np.random.default_rng(0).normal(0, 4, a.shape), 0, 255).astype(np.uint8)
    assert ha.shape == (63,)
    assert np.mean(ha != S.frame_hash(noisy)) < 0.1
    assert np.mean(ha != S.frame_hash(b)) > 0.25


def test_audio_fingerprint_robust_to_noise_and_distinct():
    sr = 8000; t = np.arange(sr * 3) / sr
    rng = np.random.default_rng(3)
    x = np.sin(2 * np.pi * 440 * t * (1 + 0.3 * np.sin(2 * np.pi * 0.7 * t))) + 0.3 * rng.normal(size=t.size)
    y = np.sin(2 * np.pi * 700 * t * (1 + 0.5 * np.sin(2 * np.pi * 0.3 * t))) + 0.3 * rng.normal(size=t.size)
    fa = S.audio_fingerprint(x)
    fa_noisy = S.audio_fingerprint(x + 0.1 * rng.normal(size=x.size))
    assert fa.shape[1] == 32
    assert S.audio_distance(fa, fa_noisy) < S.audio_distance(fa, S.audio_fingerprint(y))


def test_content_id_fits_28_bits_and_is_deterministic():
    v = np.stack([S.frame_hash(_img(i)) for i in range(4)])
    cid = S.content_id28(v)
    assert 0 <= cid < (1 << 28) and cid == S.content_id28(v.copy())
