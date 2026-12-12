"""Perceptual proxies are monotone in the added energy (a sanity check of the proxies, NOT a validation against humans)."""
import numpy as np
from reelmind_chip import perceptual as P
from tests.test_marker import textured_frame


def test_psnr_and_watson_monotone_in_noise():
    ref = textured_frame(0)
    rng = np.random.default_rng(0)
    prev_psnr, prev_d = 1e9, -1.0
    for amp in (0.5, 1.5, 4.0):
        t = np.clip(ref + rng.normal(0, amp, ref.shape), 0, 255).astype(np.uint8)
        ps = P.psnr_y(ref, t)
        d = float(np.mean(P.watson_blocks(ref, t)))
        assert ps < prev_psnr and d > prev_d
        prev_psnr, prev_d = ps, d


def test_identical_frames():
    ref = textured_frame(1)
    assert P.psnr_y(ref, ref) > 90
    assert float(np.mean(P.watson_blocks(ref, ref))) == 0.0


def test_audio_proxy_monotone_in_level():
    fs = 16000; rng = np.random.default_rng(0); t = np.arange(6 * fs) / fs
    host = 0.2 * np.sin(2 * np.pi * 440 * t) + 0.02 * rng.standard_normal(len(t))
    wm = rng.standard_normal(len(t)); X = np.fft.rfft(wm); f = np.fft.rfftfreq(len(t), 1 / fs); X[(f < 500) | (f > 4000)] = 0
    wm = np.fft.irfft(X, len(t)); wm /= np.sqrt(np.mean(wm ** 2))
    fr = []
    for db in (-50, -35, -20):
        r = P.audio_audibility(host, host + 10 ** (db / 20) * 0.2 * wm, fs)
        fr.append((r["frac_above_mask"], r["nmr_p95_db"]))
    assert fr[0][0] <= fr[1][0] <= fr[2][0] and fr[0][1] < fr[1][1] < fr[2][1]
