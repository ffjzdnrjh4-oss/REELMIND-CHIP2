import argparse, json, os, subprocess, sys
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


def test_key_sources_precedence_and_missing(tmp_path):
    kf = tmp_path / "k.txt"; kf.write_text("file-key\nignored\n")
    assert cli.resolve_key(None, str(kf), env={}) == "file-key"
    assert cli.resolve_key("arg", None, env={"REELMIND_KEY": "env-key"}) == "env-key"
    assert cli.resolve_key("arg", None, env={}) == "arg"
    with pytest.raises(SystemExit):
        cli.resolve_key(None, None, env={})


def test_canvas_validation():
    assert cli._parse_canvas("1080x1920") == (1080, 1920)
    for bad in ("1080", "1081x1920", "0x8", "axb", "-8x8"):
        with pytest.raises(SystemExit):
            cli._parse_canvas(bad)


def test_cli_key_file_end_to_end(tmp_path):
    src = str(tmp_path / "s.mp4"); _make_clip(src); kf = tmp_path / "k.txt"; kf.write_text("kk\n")
    r = subprocess.run([sys.executable, "-m", "reelmind_chip", "detect", src, "--key-file", str(kf)], cwd=ROOT, capture_output=True, text=True, env={**os.environ, "REELMIND_KEY": ""})
    assert r.returncode == 0 and json.loads(r.stdout)["detected"] is False


def test_odd_sized_and_corrupt_input(tmp_path):
    odd = str(tmp_path / "odd.mp4"); _make_clip(odd, w=642, h=362)
    assert cli.detect(odd, "k", 8.0, 0.05)["detected"] is False         # no crash on odd chroma size
    bad = tmp_path / "bad.mp4"; bad.write_bytes(b"not a video")
    with pytest.raises(Exception):
        cli.detect(str(bad), "k", 8.0, 0.05)


def test_n_pos_option_roundtrip_and_dilution(tmp_path):
    src, out = str(tmp_path / "s.mp4"), str(tmp_path / "m.mp4")
    _make_clip(src)
    cli.embed(src, out, "np-key", 77, 14.0, 0.05, n_pos=2)
    assert cli.detect(out, "np-key", 14.0, 0.05, n_pos=2)["content_id"] == 77
    ok, mis = cli.detect(out, "np-key", 14.0, 0.05, n_pos=2), cli.detect(out, "np-key", 14.0, 0.05, n_pos=10)
    assert ok["mean_abs_z"] > mis["mean_abs_z"]      # a mismatched position count only dilutes the statistic (it may still decode on a clean file)


def test_detect_align_on_cropped_file_and_requires_canvas(tmp_path):
    src, out, cr = (str(tmp_path / n) for n in ("s.mp4", "m.mp4", "c.mp4"))
    _make_clip(src, w=320, h=192)
    cli.embed(src, out, "al-key", 4711, 12.0, 0.05)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", out, "-vf", "crop=300:176:6:4:exact=1", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", cr], check=True)
    r = cli.detect(cr, "al-key", 12.0, 0.05, canvas=(320, 192), align=True)
    assert r["detected"] is True
    with pytest.raises(SystemExit):
        cli.detect(cr, "al-key", 12.0, 0.05, align=True)


def test_autotune_subcommand_rejects_unknown_profile(tmp_path):
    src = str(tmp_path / "s.mp4"); _make_clip(src, w=320, h=192)
    with pytest.raises(SystemExit):
        cli.main(["autotune", src, "--key", "k", "--profiles", "no_such_transform"])


def test_multimodal_embed_detect_and_audio_replacement(tmp_path):
    src, out, silent = (str(tmp_path / n) for n in ("s.mp4", "m.mp4", "n.mp4"))
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-f", "lavfi", "-i", "testsrc2=size=320x192:rate=30", "-f", "lavfi",
                    "-i", "anoisesrc=color=pink:amplitude=0.2:sample_rate=48000", "-t", "13", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", src], check=True)
    cli.embed(src, out, "mm-key", 9090, 12.0, 0.05, audio_db=-16.0)
    a = cli.detect_audio(out, "mm-key")
    v = cli.detect(out, "mm-key", 12.0, 0.05)
    assert a["detected"] and a["content_id"] == 9090 and v["detected"] and v["content_id"] == 9090
    assert not cli.detect_audio(out, "other")["detected"]
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", out, "-an", "-c:v", "copy", silent], check=True)   # audio replaced/removed
    assert not cli.detect_audio(silent, "mm-key")["detected"] and cli.detect(silent, "mm-key", 12.0, 0.05)["detected"]


def test_closed_set_ids_and_geometry_pilots(tmp_path):
    src, out, rot = str(tmp_path / "s.mp4"), str(tmp_path / "m.mp4"), str(tmp_path / "r.mp4")
    _make_clip(src, w=640, h=384, secs=3)
    cli.embed(src, out, "cs-key", 4242, 8.0, 0.05, pilots=1.5, pilot_k=12)
    ids = tmp_path / "ids.txt"; ids.write_text("# candidate ids\n" + "\n".join(str(i) for i in [7, 99, 4242, 123456, 2 ** 27]) + "\n")
    r = cli.detect(out, "cs-key", 8.0, 0.05, ids=cli._read_ids(str(ids)))
    assert r["detected"] and r["closed_set"]["accepted"] and r["closed_set"]["id"] == 4242
    # geometry: a horizontal flip is invisible to the plain detector, recovered by the pilots
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", out, "-vf", "hflip", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", rot], check=True)
    assert not cli.detect(rot, "cs-key", 8.0, 0.05)["detected"]
    g = cli.detect(rot, "cs-key", 8.0, 0.05, canvas=(640, 384), geometry=True, ids=cli._read_ids(str(ids)))
    assert g["sync"] and g["detected"] and g["content_id"] == 4242 and g["closed_set"]["accepted"]
    # an unmarked file must not be accepted
    assert not cli.detect(src, "cs-key", 8.0, 0.05, ids=cli._read_ids(str(ids)))["closed_set"]["accepted"]
    # the pilot route fails on a file embedded WITHOUT pilots; the ordinary route is the fallback (route field), and an unmarked file is still rejected on both routes
    nop = str(tmp_path / "nop.mp4"); cli.embed(src, nop, "cs-key", 4242, 8.0, 0.05, pilots=0.0)
    f = cli.detect(nop, "cs-key", 8.0, 0.05, geometry=True, ids=cli._read_ids(str(ids)))
    assert f["detected"] and f["content_id"] == 4242 and f["route"] == "plain-fallback"
    u = cli.detect(src, "cs-key", 8.0, 0.05, geometry=True, ids=cli._read_ids(str(ids)))
    assert not u["detected"] and not u.get("closed_set", {}).get("accepted")


def test_audio_v2_embed_detect_through_cli_with_aac(tmp_path):
    src, out = str(tmp_path / "s.mp4"), str(tmp_path / "m.mp4")
    _make_clip(src, w=320, h=192, secs=12)
    cli.embed(src, out, "au-key", 777, 8.0, 0.05, audio_db=-30.0)
    r = cli.detect_audio(out, "au-key")
    assert r["detected"] and r["content_id"] == 777
    assert not cli.detect_audio(out, "wrong-key")["detected"]
    assert not cli.detect_audio(src, "au-key")["detected"]


def test_joint_audio_video_decode_and_controls(tmp_path):
    src, out = str(tmp_path / "s.mp4"), str(tmp_path / "m.mp4")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-f", "lavfi", "-i", "testsrc2=size=320x192:rate=30", "-f", "lavfi",
                    "-i", "anoisesrc=color=pink:amplitude=0.2:sample_rate=48000", "-t", "13", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", src], check=True)
    cli.embed(src, out, "jt-key", 31337, 12.0, 0.05, audio_db=-16.0)
    ids = tmp_path / "ids.txt"; ids.write_text("\n".join(str(i) for i in [5, 31337, 999999, 2 ** 26]) + "\n")
    r = cli.detect_joint(out, "jt-key", 12.0, 0.05, ids=cli._read_ids(str(ids)))
    assert r["joint"]["detected"] and r["joint"]["content_id"] == 31337 and r["joint"]["closed_set"]["accepted"] and r["joint"]["closed_set"]["id"] == 31337
    assert r["audio"]["present"] and r["joint"]["weights"]["video"] > 0 and r["joint"]["weights"]["audio"] > 0
    assert not cli.detect_joint(out, "wrong-key", 12.0, 0.05, ids=cli._read_ids(str(ids)))["joint"]["detected"]
    u = cli.detect_joint(src, "jt-key", 12.0, 0.05, ids=cli._read_ids(str(ids)))
    assert not u["joint"]["detected"] and not u["joint"]["closed_set"]["accepted"]


def _tonal_clip(path, secs=13):
    expr = "0.3*sin(2*PI*220*t)+0.2*sin(2*PI*660*t)*(1+0.5*sin(2*PI*2*t))+0.1*sin(2*PI*1750*t)"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-f", "lavfi", "-i", "testsrc2=size=320x192:rate=30", "-f", "lavfi",
                    "-i", f"aevalsrc={expr}:s=48000:d={secs}", "-t", str(secs), "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", path], check=True)


def test_embed_audio_db_auto_picks_a_quiet_level_and_decodes(tmp_path):
    src, out = str(tmp_path / "s.mp4"), str(tmp_path / "m.mp4")
    _tonal_clip(src)
    r = cli.embed(src, out, "auto-key", 2468, 8.0, 0.05, audio_db="auto")
    assert -64.0 <= r["audio_db"] <= -20.0 and r["audio_db"] >= cli.AUTO_AUDIO_MIN_DB    # floored (post-hoc) at -48 dB
    assert r["audio_autotune"]["lowest_passing_db"] is not None and r["audio_autotune"]["margin_db"] == 4.0
    a = cli.detect_audio(out, "auto-key")
    assert a["detected"] and a["content_id"] == 2468
    assert not cli.detect_audio(out, "other-key")["detected"]


def test_embed_audio_db_auto_refuses_unsuitable_host(tmp_path, monkeypatch):
    from reelmind_chip import audio_v2
    src, out = str(tmp_path / "s.mp4"), str(tmp_path / "m.mp4")
    _tonal_clip(src)
    monkeypatch.setattr(audio_v2, "autotune_level", lambda *a, **k: {"level": -20.0, "found": None, "suitable": False, "margin_db": 4.0, "trace": []})
    with pytest.raises(SystemExit):
        cli.embed(src, out, "auto-key", 2468, 8.0, 0.05, audio_db="auto")


def test_audio_db_argument_parser():
    assert cli._audio_db_arg("auto") == "auto" and cli._audio_db_arg("-32") == -32.0
    with pytest.raises(argparse.ArgumentTypeError):
        cli._audio_db_arg("loud")


def test_audio_rate_scan_option_recovers_a_retimed_audio_track(tmp_path):
    src, out, rt = str(tmp_path / "s.mp4"), str(tmp_path / "m.mp4"), str(tmp_path / "rt.mp4")
    _make_clip(src, w=320, h=192, secs=12)
    cli.embed(src, out, "rs-key", 4321, 8.0, 0.05, audio_db=-30.0)
    assert cli.detect_audio(out, "rs-key")["detected"]
    # plain-resampling retime of the audio track by +0.07 % (the video stream is copied): ordinary decode fails, the opt-in scan recovers it
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", out, "-af", f"asetrate={int(cli.AUDIO_FS * 1.0007)},aresample={cli.AUDIO_FS}", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", rt], check=True)
    assert not cli.detect_audio(rt, "rs-key")["detected"]
    r = cli.detect_audio(rt, "rs-key", rate_scan=True)
    assert r["detected"] and r["content_id"] == 4321 and r["route"] == "rate-scan" and abs(r["eps"] - (1 / 1.0007 - 1)) < 4e-5
    assert not cli.detect_audio(rt, "wrong-key", rate_scan=True)["detected"]


def _ffmpeg_vf(src, dst, vf):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", src, "-vf", vf, "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-an", dst], check=True)


def test_dihedral_route_recovers_flips_and_90_degree_rotations_without_pilots(tmp_path):
    src, out = str(tmp_path / "s.mp4"), str(tmp_path / "m.mp4")
    _make_clip(src); cli.embed(src, out, "dih-key", 777, 8.0, 0.05)
    ids = [777] + list(range(2000, 2060))
    for name, vf, op in (("hflip", "hflip", "hflip"), ("vflip", "vflip", "vflip"), ("rot180", "hflip,vflip", "rot180"), ("rot90cw", "transpose=1", "rot90"), ("rot90ccw", "transpose=2", "rot270")):
        f = str(tmp_path / f"{name}.mp4"); _ffmpeg_vf(out, f, vf)
        plain = cli.detect(f, "dih-key", 8.0, 0.05, canvas=(640, 360), ids=ids)
        assert not plain["closed_set"]["accepted"], name                                  # the ordinary route cannot read a flipped file
        r = cli.detect(f, "dih-key", 8.0, 0.05, canvas=(640, 360), ids=ids, dihedral=True)
        assert r["route"] == f"dihedral:{op}" and r["closed_set"]["accepted"] and r["closed_set"]["id"] == 777, (name, r)
        b = cli.detect(f, "dih-key", 8.0, 0.05, canvas=(640, 360), dihedral=True)           # blind (CRC) route
        assert b["detected"] and b["content_id"] == 777 and b["route"] == f"dihedral:{op}", (name, b)


def test_dihedral_route_does_not_accept_unmarked_or_wrong_key(tmp_path):
    src, out = str(tmp_path / "s.mp4"), str(tmp_path / "m.mp4")
    _make_clip(src); cli.embed(src, out, "dih-key", 777, 8.0, 0.05)
    ids = [777] + list(range(2000, 2060))
    fl_src, fl_out = str(tmp_path / "fs.mp4"), str(tmp_path / "fm.mp4")
    _ffmpeg_vf(src, fl_src, "hflip"); _ffmpeg_vf(out, fl_out, "hflip")
    for f, key in ((fl_src, "dih-key"), (fl_out, "other-key"), (src, "dih-key")):
        r = cli.detect(f, key, 8.0, 0.05, canvas=(640, 360), ids=ids, dihedral=True)
        assert not r.get("closed_set", {}).get("accepted") and not r.get("detected"), (f, key, r)
        assert not cli.detect(f, key, 8.0, 0.05, canvas=(640, 360), dihedral=True)["detected"]


def test_dihedral_flag_is_rejected_with_joint_or_align(tmp_path, capsys):
    f = str(tmp_path / "x.mp4"); open(f, "wb").write(b"")
    for extra in (["--joint"], ["--align"]):
        try:
            cli.main(["detect", f, "--key", "k", "--dihedral"] + extra)
        except SystemExit as e:
            assert e.code == 2
        else:
            raise AssertionError("expected the argument parser to reject --dihedral with " + extra[0])
    assert "--dihedral works with" in capsys.readouterr().err
