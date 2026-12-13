"""REELMIND PROFILE COMPILER: refusals, configuration rules, real end-to-end run, and - most important - that a failed marker is reported as FAILED."""
import argparse, json, os, shutil, subprocess, sys
import pytest
from reelmind_chip import cli, profile_compiler as pc, target_profile as tp, video_io

KEY = "compiler-test-key-0123456789"
EX = os.path.join(os.path.dirname(__file__), "..", "docs", "examples", "target_profile.example.json")


def ff(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", *args], check=True)


def args_for(video, profile, out, **kw):
    ns = dict(video=video, profile=profile, out=out, key_file=None, key=KEY, job_id=None, audio="auto", pilots="off", crf=18, strength=8.0, floor=0.05,
              ack_conflicts=False, no_prepare=False, robustness=False, workers=2, plan_only=False)
    ns.update(kw)
    return argparse.Namespace(**ns)


@pytest.fixture(scope="module")
def media(tmp_path_factory):
    d = tmp_path_factory.mktemp("pc")
    clip = str(d / "clip.mp4")                      # 320x192, 3 s, no audio
    ff("-f", "lavfi", "-i", "testsrc2=size=320x192:rate=25:duration=3", "-c:v", "libx264", "-pix_fmt", "yuv420p", clip)
    odd = str(d / "odd.mp4")                        # 322x194: not a multiple of 8
    ff("-f", "lavfi", "-i", "testsrc2=size=322x194:rate=25:duration=3", "-c:v", "libx264", "-pix_fmt", "yuv420p", odd)
    aud = str(d / "aud.mp4")                        # with a 3 s sine track (< 10.4 s: audio marker must be skipped with a stated reason)
    ff("-f", "lavfi", "-i", "testsrc2=size=320x192:rate=25:duration=3", "-f", "lavfi", "-i", "sine=frequency=440:duration=3", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", aud)
    tiny = str(d / "tiny.mp4")
    ff("-f", "lavfi", "-i", "testsrc2=size=320x192:rate=25:duration=0.3", "-c:v", "libx264", "-pix_fmt", "yuv420p", tiny)
    prof = str(d / "profile.json")                  # the shipped example, with the orientation/audio statements removed (the test clips are landscape, 320x192)
    ex = json.load(open(EX)); ex["description"] = "Синтетический тестовый ролик для проверки техпроцесса, без смыслового содержания."; ex["extra"] = "Тест."
    json.dump(ex, open(prof, "w"), ensure_ascii=False)
    return {"dir": str(d), "clip": clip, "odd": odd, "aud": aud, "tiny": tiny, "profile": prof}


def run_compiler(media, name, tmp_path, **kw):
    out = str(tmp_path / "out")
    return pc.compile_job(args_for(media[name], kw.pop("profile", media["profile"]), out, **kw)), out


# ------------------------------------------------------------------ target profile
def test_example_profile_is_valid_and_has_no_conflicts():
    p = tp.normalize(tp.read_profile_file(EX))
    v = tp.validate(p)
    assert v["errors"] == [] and v["conflicts"] == []
    assert "description" in tp.manual_comments(p) and "main_goal" in tp.manual_comments(p)


def test_profile_comments_are_checked_against_the_measured_video():
    p = tp.normalize(tp.read_profile_file(EX))
    p["description"], p["topics_text"], p["extra"] = "Ролик", "", "Ролик без звука, горизонтальный"
    facts = {"audio": {"codec": "aac"}, "width": 720, "height": 1280, "duration": 12.0}
    codes = {c["code"] for c in tp.check_against_video(p, facts)["conflicts"]}
    assert codes == {"comment_no_audio_but_audio", "comment_horizontal_but_portrait"}
    p["extra"] = "обычный ролик"                                 # no explicit claim -> no conflict
    assert tp.check_against_video(p, facts) == {"conflicts": [], "warnings": []}


def test_target_profile_file_errors_are_clear(tmp_path):
    with pytest.raises(tp.ProfileError, match="not found"):
        tp.read_profile_file(str(tmp_path / "nope.json"))
    bad = tmp_path / "bad.json"; bad.write_text("{oops")
    with pytest.raises(tp.ProfileError, match="not valid JSON"):
        tp.read_profile_file(str(bad))
    lst = tmp_path / "list.json"; lst.write_text("[1,2]")
    with pytest.raises(tp.ProfileError, match="JSON object"):
        tp.read_profile_file(str(lst))


def test_workspace_questionnaire_is_the_same_definition():
    ws = os.path.join(os.path.dirname(__file__), "..", "REELMIND-WORKSPACE", "config", "profile_options.json")
    assert os.path.realpath(ws) == os.path.realpath(tp.OPTIONS_FILE)


# ------------------------------------------------------------------ refusals (nothing may be embedded)
@pytest.mark.parametrize("what", ["video", "profile", "key", "badprofile", "errors", "conflict", "tiny", "odd_no_prepare"])
def test_compiler_refuses_instead_of_guessing(media, tmp_path, what):
    kw = {}
    name = "clip"
    if what == "video":
        media = {**media, "clip": str(tmp_path / "missing.mp4")}
    elif what == "profile":
        kw["profile"] = str(tmp_path / "missing.json")
    elif what == "key":
        kw["key"] = None
    elif what == "badprofile":
        bad = tmp_path / "bad.json"; bad.write_text("{oops"); kw["profile"] = str(bad)
    elif what == "errors":
        empty = tmp_path / "empty.json"; empty.write_text(json.dumps({"description": "x"})); kw["profile"] = str(empty)
    elif what == "conflict":
        p = json.load(open(media["profile"])); p["extra"] = "ролик с озвучкой и музыкой"; f = tmp_path / "c.json"; f.write_text(json.dumps(p)); kw["profile"] = str(f)   # the clip has NO audio
    elif what == "tiny":
        name = "tiny"
    elif what == "odd_no_prepare":
        name = "odd"; kw["no_prepare"] = True
    out = str(tmp_path / "out")
    with pytest.raises(pc.CompilerError):
        pc.compile_job(args_for(media[name], kw.pop("profile", media["profile"]), out, **kw))
    assert not any(n.startswith("RM-") for n in os.listdir(out)) if os.path.isdir(out) else True        # no job folder was created


def test_conflicts_can_be_acknowledged_and_are_recorded(media, tmp_path):
    p = json.load(open(media["profile"])); p["extra"] = "ролик с озвучкой и музыкой"; f = tmp_path / "c.json"; f.write_text(json.dumps(p))
    (code, prof), _ = run_compiler(media, "clip", tmp_path, profile=str(f), ack_conflicts=True, plan_only=True)
    assert code == 0 and prof["status"] == "planned" and prof["target_profile"]["conflicts_acknowledged"]
    assert [c["code"] for c in prof["target_profile"]["validation"]["conflicts"]] == ["comment_audio_but_none"]


# ------------------------------------------------------------------ configuration rules
def _facts(**kw):
    f = {"width": 720, "height": 1280, "duration": 12.0, "frames": 360, "frame_size_multiple_of_8": True, "audio": {"codec": "aac", "duration": 12.0}}
    f.update(kw)
    return f


def test_audio_is_marked_only_when_long_enough_and_the_reason_is_recorded():
    a = args_for("v", "p", "o")
    assert pc.choose_config(_facts(), a)[0]["audio"]["enabled"]
    short = pc.choose_config(_facts(audio={"codec": "aac", "duration": 5.0}), a)[0]["audio"]
    assert not short["enabled"] and "10.4" in short["reason"]
    assert not pc.choose_config(_facts(audio=None), a)[0]["audio"]["enabled"]
    assert not pc.choose_config(_facts(), args_for("v", "p", "o", audio="off"))[0]["audio"]["enabled"]


def test_pilot_rules_follow_the_measured_configurations():
    c = lambda facts, p: pc.choose_config(facts, args_for("v", "p", "o", pilots=p))[0]["pilots"]
    assert not c(_facts(), "off")["enabled"]
    assert c(_facts(duration=12.0), "auto")["amplitude"] == 0.45 and c(_facts(duration=3.0), "auto")["amplitude"] == 0.6
    small = c(_facts(width=320, height=192), "auto")
    assert not small["enabled"] and "320x192" in small["reason"]
    with pytest.raises(pc.CompilerError):
        c(_facts(), "7")
    with pytest.raises(pc.CompilerError):
        c(_facts(), "banana")


def test_odd_frame_size_gets_a_declared_crop_and_never_silently_rescaled():
    cfg, dec, _ = pc.choose_config(_facts(width=322, height=194, frame_size_multiple_of_8=False), args_for("v", "p", "o"))
    assert cfg["prepare"]["to"] == [320, 192] and cfg["canvas"] == [320, 192] and cfg["prepare"]["removed_px"] == [2, 2]
    assert any(d["param"] == "prepare" for d in dec)


def test_audience_answers_do_not_change_the_marker_parameters():
    a = args_for("v", "p", "o")
    assert pc.choose_config(_facts(), a)[0] == pc.choose_config(_facts(), a)[0]
    cfg, dec, _ = pc.choose_config(_facts(), a)
    link = [d for d in dec if d["param"] == "target_profile -> marker"][0]
    assert link["value"] is None and "no rule" in link["rule"]


def test_content_id_is_28_bit_deterministic_and_collision_safe():
    reg = {"ids": {}}
    a = pc.allocate_content_id("RM-20260101-000000-aaaa", "v" * 64, reg)
    assert a == pc.allocate_content_id("RM-20260101-000000-aaaa", "v" * 64, reg) and 0 < a < 1 << 28
    reg["ids"][str(a)] = {"job_id": "RM-20260101-000000-bbbb"}
    assert pc.allocate_content_id("RM-20260101-000000-aaaa", "v" * 64, reg) != a
    ids = pc.decoy_ids("RM-20260101-000000-aaaa", a, reg)
    assert ids[0] == a and len(set(ids)) == len(ids) >= 16


# ------------------------------------------------------------------ real runs
def test_end_to_end_verified_run_with_independent_decoder(media, tmp_path):
    (code, prof), out = run_compiler(media, "clip", tmp_path)
    assert code == 0 and prof["status"] == "verified", prof.get("verification", {}).get("checks")
    names = {c["name"] for c in prof["verification"]["checks"] if c["ok"]}
    assert {"source_file_unchanged", "chip_blind_decode", "chip_payload_crc_and_id", "chip_closed_set", "independent_video_decode", "negative_control_chip", "negative_control_independent"} <= names
    assert prof["verification"]["details"]["independent"]["video"]["content_id"] == prof["content_id"]
    jdir = os.path.join(out, prof["job_id"])
    for f in ("profile.json", "report.json", "report.md", "clip_marked.mp4"):
        assert os.path.getsize(os.path.join(jdir, f)) > 0
    reg = json.load(open(os.path.join(out, "registry.json")))
    assert reg["ids"][str(prof["content_id"])]["job_id"] == prof["job_id"]
    saved = json.load(open(os.path.join(jdir, "profile.json")))
    for k in ("job_id", "content_id", "video", "target_profile", "chip_config", "encoder", "success_criteria", "created_at", "status", "marker_link"):
        assert k in saved
    assert KEY not in open(os.path.join(jdir, "profile.json")).read() + open(os.path.join(jdir, "report.md")).read()
    # the 48-bit payload carries nothing but the id: the decoder returns the id and the profile is only reachable through the registry
    assert "audience" not in json.dumps(prof["verification"]["details"]["chip_video"])


def test_rerun_with_same_job_id_never_overwrites(media, tmp_path):
    (code, prof), out = run_compiler(media, "clip", tmp_path, plan_only=True)
    with pytest.raises(pc.CompilerError, match="already exists"):
        pc.compile_job(args_for(media["clip"], media["profile"], out, job_id=prof["job_id"], plan_only=True))


def test_odd_size_video_is_cropped_and_verified(media, tmp_path):
    (code, prof), _ = run_compiler(media, "odd", tmp_path)
    assert code == 0 and prof["status"] == "verified" and prof["chip_config"]["prepare"]["to"] == [320, 192]
    assert prof["video"]["prepared"]["sha256"] != prof["video"]["sha256"]


def test_short_audio_is_skipped_with_reason_and_the_audio_stream_survives(media, tmp_path):
    (code, prof), _ = run_compiler(media, "aud", tmp_path)
    assert code == 0 and not prof["chip_config"]["audio"]["enabled"] and "10.4" in prof["chip_config"]["audio"]["reason"]
    assert any(c["name"] == "audio_stream_present" and c["ok"] for c in prof["verification"]["checks"])


def test_a_file_without_the_marker_is_reported_as_FAILED_never_as_success(media, tmp_path, monkeypatch):
    """If the encoder 'succeeds' but the marker is not in the file, the job must end 'failed' with exit code 1 (the whole point of the independent check)."""
    def fake_embed(src, dst, key, cid, strength, floor, **kw):
        shutil.copy(src, dst)                                   # exit 0, a file exists, NO marker inside
        return {"out": dst, "params": "fake", "content_id": cid}
    monkeypatch.setattr(cli, "embed", fake_embed)
    (code, prof), out = run_compiler(media, "clip", tmp_path)
    failed = {c["name"] for c in prof["verification"]["checks"] if c["required"] and not c["ok"]}
    assert code == 1 and prof["status"] == "failed"
    assert {"chip_blind_decode", "chip_closed_set", "independent_video_decode"} <= failed
    assert "НЕ ПРОЙДЕНО" in open(os.path.join(out, prof["job_id"], "report.md"), encoding="utf-8").read()


def test_an_encoder_that_raises_fails_the_job_with_the_reason(media, tmp_path, monkeypatch):
    def boom(*a, **k):
        raise SystemExit("--audio-db auto: this audio is UNSUITABLE")
    monkeypatch.setattr(cli, "embed", boom)
    (code, prof), _ = run_compiler(media, "clip", tmp_path)
    assert code == 1 and prof["status"] == "failed" and "UNSUITABLE" in prof["failure"]["reason"]


def test_a_marker_with_the_wrong_id_is_not_accepted(media, tmp_path, monkeypatch):
    real = cli.embed
    monkeypatch.setattr(cli, "embed", lambda src, dst, key, cid, *a, **k: real(src, dst, key, (cid % 1000) + 1, *a, **k))
    (code, prof), _ = run_compiler(media, "clip", tmp_path)
    failed = {c["name"] for c in prof["verification"]["checks"] if c["required"] and not c["ok"]}
    assert code == 1 and "chip_payload_crc_and_id" in failed and "independent_video_decode" in failed


def test_cli_entry_point_refuses_with_exit_code_2(media, tmp_path):
    r = subprocess.run([sys.executable, "-m", "reelmind_chip", "profile", "--video", media["clip"], "--profile", str(tmp_path / "nope.json"), "--out", str(tmp_path / "o"), "--key", KEY],
                       capture_output=True, text=True)
    assert r.returncode == 2 and "refused" in r.stderr and "Traceback" not in r.stderr
