import subprocess
from reelmind_chip import tune


def _clip(path, src="testsrc2=size=320x192:rate=30", secs=2):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-f", "lavfi", "-i", src, "-t", str(secs),
                    "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", path], check=True)


def test_autotune_finds_a_rung_and_applies_margin(tmp_path):
    p = str(tmp_path / "c.mp4"); _clip(p)
    r = tune.autotune(p, "k", 0.0, 1.5, ladder=((12.0, 0.05), (14.0, 0.05)), profiles=("x264_crf28",), margin=1)
    assert r["status"] == "ok" and r["first_pass"]["alpha"] == 12.0 and r["chosen"]["alpha"] == 14.0


def test_autotune_reports_unsafe_when_nothing_passes(tmp_path):
    p = str(tmp_path / "c.mp4"); _clip(p)
    r = tune.autotune(p, "k", 0.0, 1.5, ladder=((0.5, 0.05),), profiles=("x264_crf33",))
    assert r["status"] == "unsafe" and r["chosen"] is None
