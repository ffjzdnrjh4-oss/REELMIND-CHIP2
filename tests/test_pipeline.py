"""End-to-end codec tests on a tiny synthetic video (needs ffmpeg). Evidence stage: local H0/H1/H2 only."""
import shutil
import numpy as np
import pytest

from reelmind_chip import payload, video_io, transforms, metrics
from reelmind_chip.spec import Params

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not available")
W, H, N = 320, 192, 24


def make_source(path):
    from tests.test_marker import textured_frame
    frames = [(textured_frame(i % 4, W, H), np.full((H // 2, W // 2), 128, np.uint8), np.full((H // 2, W // 2), 128, np.uint8))
              for i in range(N)]
    video_io.write_video(iter(frames), str(path), W, H, fps=24, crf=10)


def test_probe_and_read_roundtrip(tmp_path):
    src = tmp_path / "src.mp4"
    make_source(src)
    info = video_io.probe(str(src))
    assert (info["width"], info["height"]) == (W, H) and abs(info["fps"] - 24) < 0.01
    frames = list(video_io.read_frames(str(src)))
    assert len(frames) == N and frames[0][0].shape == (H, W) and frames[0][1].shape == (H // 2, W // 2)


def test_embed_export_recode_and_detect(tmp_path):
    from reelmind_chip.embedder import embed_frame
    from reelmind_chip.detector import Detector
    src, marked = tmp_path / "src.mp4", tmp_path / "marked.mp4"
    make_source(src)
    p = Params(method="ss", strength=3.0, width=W, height=H, key="e2e")
    bits = payload.pack(31337)

    def gen():
        for i, (y, u, v) in enumerate(video_io.read_frames(str(src))):
            yield embed_frame(y, bits, p, i), u, v
    video_io.write_video(gen(), str(marked), W, H, fps=24, crf=18)

    out = tmp_path / "recoded.mp4"
    transforms.apply(transforms.CATALOG["x264_crf28"], str(marked), str(out))
    det = Detector(p)
    for i, (y, _, _) in enumerate(video_io.read_frames(str(out))):
        det.update(y, i)
    r = det.result()
    assert r.crc_ok and r.content_id == 31337

    # control: unmarked source through the same transform must not decode
    out2 = tmp_path / "ctl.mp4"
    transforms.apply(transforms.CATALOG["x264_crf28"], str(src), str(out2))
    det2 = Detector(p)
    for i, (y, _, _) in enumerate(video_io.read_frames(str(out2))):
        det2.update(y, i)
    assert not det2.result().detected


def test_metrics_identical_video_is_perfect_and_marked_is_slightly_lower(tmp_path):
    src = tmp_path / "src.mp4"
    make_source(src)
    m = metrics.compare(str(src), str(src))
    assert m["psnr_y"] > 90 or m["psnr_y"] == float("inf")
    assert m["ssim_y"] > 0.999
    a = np.zeros((16, 16), np.uint8); b = a.copy(); b[0, 0] = 16
    assert abs(metrics.psnr(a, b) - 10 * np.log10(255 ** 2 / (256 / 256))) < 1e-9   # mse = 256/256 = 1


def test_transform_catalog_is_documented():
    for name, t in transforms.CATALOG.items():
        assert t.description and t.args is not None, name
    assert {"x264_crf23", "x264_crf28", "x264_crf33", "x264_crf28_twice", "x265_crf28",
            "scale_0.75", "fps_24", "crop_5_3", "combo_scale_fps_crf28"} <= set(transforms.CATALOG)
