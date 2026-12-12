import json, os, subprocess, sys
import numpy as np
import pytest
from reelmind_chip import cli, video_io

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _make_clip(path, w=640, h=360, secs=2):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-f", "lavfi", "-i", f"testsrc2=size={w}x{h}:rate=30",
                    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000", "-t", str(secs), "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest", path], check=True)


def test_embed_detect_roundtrip_and_audio_preserved(tmp_path):
    src, out = str(tmp_path / "s.mp4"), str(tmp_path / "m.mp4")
    _make_clip(src)
    cli.embed(src, out, "unit-key", 4242, 8.0, 0.05)
    assert video_io.probe(out)["audio"] is not None
    r = cli.detect(out, "unit-key", 8.0, 0.05)
    assert r["detected"] and r["content_id"] == 4242
    assert not cli.detect(out, "other-key", 8.0, 0.05)["detected"]
    assert not cli.detect(src, "unit-key", 8.0, 0.05)["detected"]          # unmarked


def test_size_not_multiple_of_8_is_refused(tmp_path):
    src = str(tmp_path / "s.mp4")
    _make_clip(src, w=642, h=362)
    with pytest.raises(SystemExit):
        cli.embed(src, str(tmp_path / "o.mp4"), "k", 1, 8.0, 0.05)


def test_module_entry_point_prints_json(tmp_path):
    src = str(tmp_path / "s.mp4"); _make_clip(src)
    r = subprocess.run([sys.executable, "-m", "reelmind_chip", "detect", src, "--key", "k"], cwd=ROOT, capture_output=True, text=True)
    assert r.returncode == 0 and json.loads(r.stdout)["detected"] is False
