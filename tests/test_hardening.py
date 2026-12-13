"""Overnight hardening tests: every test here reproduces a defect that was confirmed on the unmodified code (see docs/OVERNIGHT_ENGINEERING_REPORT.md)."""
import json, os, re, subprocess, sys
import numpy as np
import pytest
from reelmind_chip import video_io, cli, payload
from reelmind_chip.pipeline import decode_file
from reelmind_chip.spec import Params


def ff(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", *args], check=True)


def psnr(a, b):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", a, "-i", b, "-lavfi", "psnr", "-f", "null", "-"], capture_output=True, text=True)
    return float(re.search(r"average:([\d.]+)", r.stderr).group(1))


@pytest.fixture(scope="module")
def clips(tmp_path_factory):
    d = tmp_path_factory.mktemp("hard")
    land = str(d / "land.mp4")
    ff("-f", "lavfi", "-i", "testsrc2=size=320x192:rate=25:duration=3", "-c:v", "libx264", "-pix_fmt", "yuv420p", land)
    rot = str(d / "rot.mp4")
    ff("-display_rotation", "90", "-i", land, "-c", "copy", rot)
    rot180 = str(d / "rot180.mp4")
    ff("-display_rotation", "180", "-i", land, "-c", "copy", rot180)
    return {"dir": str(d), "land": land, "rot": rot, "rot180": rot180}


def test_probe_reports_display_size_of_rotated_video(clips):
    i = video_io.probe(clips["rot"])
    assert (i["width"], i["height"]) == (192, 320) and abs(i["rotation"]) == 90
    j = video_io.probe(clips["land"])
    assert (j["width"], j["height"]) == (320, 192) and j["rotation"] == 0
    assert (video_io.probe(clips["rot180"])["width"], video_io.probe(clips["rot180"])["height"]) == (320, 192)


def test_embed_of_rotated_video_keeps_the_picture(clips):
    out = os.path.join(clips["dir"], "rot_marked.mp4")
    cli.embed(clips["rot"], out, "k-hard", 4242, 8.0, 0.05)
    o = video_io.probe(out)
    assert (o["width"], o["height"]) == (192, 320) and o["rotation"] == 0
    ref = os.path.join(clips["dir"], "rot_upright.mp4")           # what a viewer sees: the source with the rotation applied
    ff("-i", clips["rot"], "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", ref)
    assert psnr(out, ref) > 30.0                                  # before the fix: ~16 dB (scrambled picture)
    p = cli._params(o, "k-hard", 8.0, 0.05)
    r = decode_file(out, [("k", p, "none")], (192, 320), payload.pack(4242))["k"]
    assert r["exact"]


@pytest.mark.parametrize("name", ["missing.mp4", "notvideo.txt", "audio_only.m4a"])
def test_probe_gives_clear_error_for_unusable_input(clips, name):
    path = os.path.join(clips["dir"], name)
    if name == "notvideo.txt":
        open(path, "w").write("hello")
    if name == "audio_only.m4a":
        ff("-f", "lavfi", "-i", "sine=duration=1", "-c:a", "aac", path)
    with pytest.raises(video_io.VideoError):
        video_io.probe(path)


def test_cli_reports_unusable_input_without_traceback(clips):
    r = subprocess.run([sys.executable, "-m", "reelmind_chip", "embed", os.path.join(clips["dir"], "missing.mp4"), "/tmp/x.mp4", "--id", "1", "--key", "k"], capture_output=True, text=True)
    assert r.returncode == 2 and "Traceback" not in r.stderr and "missing.mp4" in r.stderr


def test_variable_frame_rate_keeps_duration_and_audio_sync(clips):
    vfr = os.path.join(clips["dir"], "vfr.mp4")
    ff("-f", "lavfi", "-i", "testsrc2=size=320x192:rate=30:duration=6", "-f", "lavfi", "-i", "sine=frequency=500:duration=6", "-vf", "select='lt(mod(n,6),3)'", "-fps_mode", "passthrough",
       "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", vfr)
    src = video_io.probe(vfr)
    out = os.path.join(clips["dir"], "vfr_marked.mp4")
    cli.embed(vfr, out, "k-hard", 99, 8.0, 0.05)
    o = video_io.probe(out)
    assert abs(o["duration"] - src["duration"]) < 0.15, (src["duration"], o["duration"])


# ---------------------------------------------------------------- speed / memory changes: results must stay identical
KEY = "hardening-test-key"


@pytest.fixture(scope="module")
def marked(tmp_path_factory):
    d = tmp_path_factory.mktemp("spd")
    src = str(d / "src.mp4")
    ff("-f", "lavfi", "-i", "testsrc2=size=320x192:rate=25:duration=3", "-c:v", "libx264", "-pix_fmt", "yuv420p", src)
    out = str(d / "m.mp4")
    cli.embed(src, out, KEY, 1234567, 8.0, 0.05)
    big = str(d / "big.mp4")                                  # pilots need a larger canvas than 320x192 (same on the unmodified code: no sync there)
    ff("-f", "lavfi", "-i", "testsrc2=size=640x384:rate=25:duration=3", "-c:v", "libx264", "-pix_fmt", "yuv420p", big)
    pil = str(d / "p.mp4")
    cli.embed(big, pil, KEY, 1234567, 8.0, 0.05, pilots=1.5)
    return {"dir": str(d), "src": src, "out": out, "pil": pil}


def test_pilot_image_cache_is_bit_identical_and_read_only():
    from reelmind_chip import geometry as G
    a = G.pilot_image((192, 320), KEY, 0.6, 12)
    b = G._pilot_image_cached.__wrapped__((192, 320), KEY, 0.6, 12, (0.075, 0.26))      # the uncached computation
    assert np.array_equal(a, b) and a.dtype == np.float32
    assert a is G.pilot_image((192, 320), KEY, 0.6, 12)                                  # served from the cache
    assert not a.flags.writeable
    assert not np.array_equal(a, G.pilot_image((192, 320), KEY + "x", 0.6, 12))          # a different key is a different image


def test_ordered_map_keeps_order_and_propagates_errors():
    items = list(range(50))
    for w in (1, 2, 4):
        assert list(cli._ordered_map(lambda i: i * i, items, w)) == [i * i for i in items]
    def boom(i):
        if i == 7:
            raise ValueError("frame 7")
        return i
    with pytest.raises(ValueError, match="frame 7"):
        list(cli._ordered_map(boom, range(20), 3))


def test_threaded_embed_output_equals_serial(clips, tmp_path):
    a, b = str(tmp_path / "a.mp4"), str(tmp_path / "b.mp4")
    cli.embed(clips["land"], a, KEY, 99, 8.0, 0.05, workers=1)
    cli.embed(clips["land"], b, KEY, 99, 8.0, 0.05, workers=4)
    assert open(a, "rb").read() == open(b, "rb").read()


def test_closed_set_reads_the_file_once_and_reports_the_blind_result(marked, monkeypatch):
    from reelmind_chip import pipeline
    calls = []
    real = video_io.read_frames
    monkeypatch.setattr(video_io, "read_frames", lambda *a, **k: (calls.append(1), real(*a, **k))[1])
    r = cli.detect(marked["out"], KEY, 8.0, 0.05, ids=[5, 1234567, 77])
    assert len(calls) == 1
    assert r["detected"] and r["content_id"] == 1234567 and r["closed_set"]["accepted"] and r["closed_set"]["id"] == 1234567
    blind = cli.detect(marked["out"], KEY, 8.0, 0.05)
    assert {k: r[k] for k in ("detected", "content_id", "mean_abs_z", "frames")} == blind


def test_inv_e_weighting_still_gets_block_energy(marked):
    from reelmind_chip.detector import Detector
    p = Params(method="ss", strength=8.0, key=KEY, width=320, height=192, n_pos=10, band="mid", masking=True, temporal="static", fec=True, mask_floor=0.05)
    zs = {}
    for w in ("none", "inv_e"):
        d = Detector(p, weighting=w)
        for i, (y, _, _) in enumerate(video_io.read_frames(marked["out"])):
            d.update(y, i)
        zs[w] = d.result()
    assert zs["none"].detected and zs["inv_e"].detected
    assert not np.allclose(zs["none"].z, zs["inv_e"].z)                 # the weighting really changes the statistic


def test_decode_aligned_streams_frames(marked):
    """decode_aligned used to hold every decoded frame; now only the search frames are alive at once."""
    import tracemalloc
    from reelmind_chip import pipeline
    p = Params(method="ss", strength=8.0, key=KEY, width=320, height=192, n_pos=10, band="mid", masking=True, temporal="static", fec=True, mask_floor=0.05)
    n_frames = sum(1 for _ in video_io.read_frames(marked["out"]))
    frame_bytes = 320 * 192
    tracemalloc.start()
    r = pipeline.decode_aligned(marked["out"], p, search_frames=2, max_shift=1)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert r["detected"]
    assert peak < n_frames * frame_bytes * 3 // 2          # the old code held n_frames * frame_bytes of luma plus the same again in copies


def test_geometric_decode_gives_same_result_when_streamed(marked):
    from reelmind_chip import pipeline
    p = Params(method="ss", strength=8.0, key=KEY, width=640, height=384, n_pos=10, band="mid", masking=True, temporal="static", fec=True, mask_floor=0.05)
    r = pipeline.decode_geometric(marked["pil"], p, (640, 384), [3, 1234567], 12, 200)
    assert r["sync"] and r["detected"] and r["content_id"] == 1234567 and r["cs_accepted"]


def test_cli_ids_option_needs_a_file_and_says_so(marked):
    r = subprocess.run([sys.executable, "-m", "reelmind_chip", "detect", marked["out"], "--key", KEY, "--ids", "1,2,3"], capture_output=True, text=True)
    assert r.returncode != 0 and "Traceback" not in r.stderr and "--ids" in r.stderr
