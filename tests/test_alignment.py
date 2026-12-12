import numpy as np
import pytest
from reelmind_chip import payload
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.detector import Detector, search_alignment

W, H = 192, 128


def _marked(key="ak", n=3, strength=10.0):
    p = Params(method="ss", strength=strength, key=key, width=W, height=H, n_pos=10, masking=True, temporal="static", fec=True, mask_floor=0.35)
    rng = np.random.default_rng(3)
    base = np.clip(128 + 40 * np.sin(np.add.outer(np.arange(H), np.arange(W)) / 7.0) + rng.normal(0, 12, (H, W)), 0, 255).astype(np.uint8)
    bits = payload.pack(777)
    return p, bits, [embed_frame(base, bits, p, i) for i in range(n)]


def _decode(p, frames, phase, shift):
    d = Detector(p)
    for i, y in enumerate(frames):
        d.update(y, i, phase, shift)
    return d.result()


@pytest.mark.parametrize("cx,cy", [(0, 0), (3, 5), (8, 8), (13, 2), (21, 17)])
def test_crop_recovered_by_signed_search(cx, cy):
    p, bits, fr = _marked()
    cropped = [f[cy:, cx:] for f in fr]
    ph, sh = search_alignment(p, cropped, max_shift=3, signed=True)
    r = _decode(p, cropped, ph, sh)
    assert r.detected and r.content_id == 777


@pytest.mark.parametrize("ax,ay", [(5, 3), (16, 16), (20, 11)])
def test_pad_recovered_by_signed_search(ax, ay):
    p, bits, fr = _marked()
    padded = [np.pad(f, ((ay, 0), (ax, 0)), constant_values=16) for f in fr]
    ph, sh = search_alignment(p, padded, max_shift=3, signed=True)
    r = _decode(p, padded, ph, sh)
    assert r.detected and r.content_id == 777


def test_unaligned_decode_fails_without_search_and_wrong_key_not_detected():
    p, bits, fr = _marked()
    cropped = [f[5:, 3:] for f in fr]
    assert not _decode(p, cropped, (0, 0), (0, 0)).detected
    pw = Params(method="ss", strength=10.0, key="other", width=W, height=H, n_pos=10, masking=True, temporal="static", fec=True, mask_floor=0.35)
    ph, sh = search_alignment(pw, cropped, max_shift=3, signed=True)
    assert not _decode(pw, cropped, ph, sh).detected


def test_decode_aligned_on_cropped_file(tmp_path):
    import subprocess
    from reelmind_chip import cli, pipeline
    src, marked, cropped = (str(tmp_path / n) for n in ("s.mp4", "m.mp4", "c.mp4"))
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-f", "lavfi", "-i", "testsrc2=size=320x192:rate=30", "-t", "1.5",
                    "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", src], check=True)
    cli.embed(src, marked, "da-key", 31337, 12.0, 0.05)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", marked, "-vf", "crop=300:176:5:3:exact=1", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", cropped], check=True)
    p = cli._params({"width": 320, "height": 192}, "da-key", 12.0, 0.05)
    r = pipeline.decode_aligned(cropped, p, search_frames=2, max_shift=2)
    assert r["detected"]
    assert r["phase"] != (0, 0) or r["shift"] != (0, 0)
    pw = cli._params({"width": 320, "height": 192}, "wrong", 12.0, 0.05)
    assert not pipeline.decode_aligned(cropped, pw, search_frames=2, max_shift=2)["detected"]
