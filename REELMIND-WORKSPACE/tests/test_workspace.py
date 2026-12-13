import json, os, subprocess, sys
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import wslib as w

GOOD = {"gender": ["women"], "age": ["25-34", "35-44"], "geo": ["ru", "ge"], "geo_text": "Тбилиси, Москва", "language": ["ru"], "language_text": "", "topics": ["selfdev"], "topics_text": "",
        "goals": ["views", "saves"], "main_goal": "saves", "description": "Короткое видео о том, как за пять минут в день привести в порядок финансы; в кадре человек у доски; ждём сохранений.", "extra": ""}


@pytest.fixture
def ws(tmp_path, monkeypatch):
    for k in ("uploads", "profiles", "jobs", "processed-videos", "reports"):
        monkeypatch.setitem(w.DIRS, k, str(tmp_path / k))
    monkeypatch.setattr(w, "KEY_FILE", str(tmp_path / ".secrets" / "marker.key"))
    monkeypatch.setattr(w, "REGISTRY", str(tmp_path / "jobs" / "_registry.json"))
    monkeypatch.setattr(w, "ROOT", str(tmp_path))
    return tmp_path


def make_video(path, secs=2, size="320x240", extra=()):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=size={size}:rate=25:duration={secs}", *extra, "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)
    return str(path)


def doc(jid="RM-20261213-120000-ab12", profile=None, confirmed=True, video=None):
    d = {"id": jid, "createdAt": "2026-12-13T12:00:00Z", "video": video or {"name": "x.mp4"}, "profile": profile or GOOD}
    if confirmed:
        d["confirmedAt"] = "2026-12-13T12:05:00Z"
    return d


# ---- questionnaire
def test_valid_profile_has_no_errors():
    v = w.validate_profile(w.normalize_profile(GOOD))
    assert v["errors"] == [] and v["conflicts"] == []


def test_required_answers_missing():
    p = w.normalize_profile({"description": "коротко"})
    codes = {e["code"] for e in w.validate_profile(p)["errors"]}
    assert {"gender_missing", "age_missing", "geo_missing", "language_missing", "topics_missing", "goals_missing", "description_missing"} <= codes


def test_free_text_can_replace_selection_for_geo():
    p = dict(GOOD, geo=[], geo_text="Армения, Ереван")
    assert not [e for e in w.validate_profile(w.normalize_profile(p))["errors"] if e["code"] == "geo_missing"]


def test_conflicts_detected():
    p = dict(GOOD, gender=["any", "men"], main_goal="reposts")
    c = {x["code"] for x in w.validate_profile(w.normalize_profile(p))["conflicts"]}
    assert c == {"gender_any_vs_specific", "main_goal_not_selected"}


def test_unknown_option_is_error_not_silent():
    p = w.normalize_profile(dict(GOOD, age=["99+"]))
    assert any(e["code"] == "age_unknown" for e in w.validate_profile(p)["errors"])


def test_other_without_text_warns():
    p = w.normalize_profile(dict(GOOD, topics=["other"], topics_text=""))
    assert any(x["code"] == "topics_other_empty" for x in w.validate_profile(p)["warnings"])


def test_text_is_sanitised_and_limited():
    p = w.normalize_profile(dict(GOOD, description="a\x00b\x07" + "x" * 9000))
    assert "\x00" not in p["description"] and len(p["description"]) <= 4000


def test_multi_select_and_options_come_from_single_file():
    q = {x["id"]: x for x in w.load_options()["questions"]}
    assert [o[0] for o in q["age"]["options"]] == ["13-17", "18-24", "25-34", "35-44", "45-54", "55-64", "65+"]
    assert len(q["goals"]["options"]) == 9 and q["goals"]["main"] == "main_goal" and len(q) == 8


# ---- job ids / ingest / immutability / confirmation gate
def test_bad_job_id_rejected(ws):
    for bad in ("../x", "RM-1", "RM-20261213-120000-AB12", ""):
        with pytest.raises(w.WorkspaceError):
            w.job_dir(bad)


def test_ingest_keeps_original_readonly_and_refuses_overwrite(ws):
    v = make_video(ws / "a.mp4")
    job = w.ingest(doc(), v)
    orig = os.path.join(str(ws), job["source"]["file"])
    assert oct(os.stat(orig).st_mode & 0o777) == "0o444" and job["status"] == "confirmed"
    assert w.sha256_file(orig) == w.sha256_file(v)
    other = make_video(ws / "b.mp4", secs=3)
    with pytest.raises(w.WorkspaceError, match="DIFFERENT"):
        w.ingest(doc(), other)
    assert w.sha256_file(orig) == w.sha256_file(v)


def test_ingest_detects_corrupted_transfer(ws):
    v = make_video(ws / "a.mp4")
    with pytest.raises(w.WorkspaceError, match="sha256"):
        w.ingest(doc(video={"name": "a.mp4", "sha256": "0" * 64}), v)


def test_unconfirmed_job_cannot_be_analysed_or_processed(ws):
    v = make_video(ws / "a.mp4")
    job = w.ingest(doc(confirmed=False), v)
    assert job["status"] == "submitted"
    an = {"summary": "s", "observed": "o", "audience_fit": "f", "decision": "proceed"}
    with pytest.raises(w.WorkspaceError, match="NOT confirmed"):
        w.submit_analysis(job["id"], an)
    with pytest.raises(w.WorkspaceError, match="not 'ready'"):
        w.process(job["id"])


def test_confirmation_arrives_with_second_ingest(ws):
    v = make_video(ws / "a.mp4")
    w.ingest(doc(confirmed=False), v)
    assert w.ingest(doc(confirmed=True), v)["status"] == "confirmed"


def test_conflicts_must_be_acknowledged_or_clarified(ws):
    v = make_video(ws / "a.mp4")
    job = w.ingest(doc(profile=dict(GOOD, gender=["any", "women"])), v)
    an = {"summary": "s", "observed": "o", "audience_fit": "f", "decision": "proceed"}
    with pytest.raises(w.WorkspaceError, match="acknowledged"):
        w.submit_analysis(job["id"], an)
    assert w.submit_analysis(job["id"], dict(an, decision="clarify", questions=["Кому адресовано?"]))["status"] == "needs_clarification"
    assert w.submit_analysis(job["id"], dict(an, conflicts_ack={"gender_any_vs_specific": "treated as women, user confirmed"}))["status"] == "ready"


def test_validation_errors_block_proceed(ws):
    v = make_video(ws / "a.mp4")
    job = w.ingest(doc(profile=dict(GOOD, goals=[])), v)
    with pytest.raises(w.WorkspaceError, match="validation errors"):
        w.submit_analysis(job["id"], {"summary": "s", "observed": "o", "audience_fit": "f", "decision": "proceed"})


def test_analysis_requires_real_content(ws):
    v = make_video(ws / "a.mp4")
    job = w.ingest(doc(), v)
    with pytest.raises(w.WorkspaceError, match="observed"):
        w.submit_analysis(job["id"], {"summary": "s", "observed": " ", "audience_fit": "f", "decision": "proceed"})
    with pytest.raises(w.WorkspaceError, match="blocking"):
        w.submit_analysis(job["id"], {"summary": "s", "observed": "o", "audience_fit": "f", "decision": "proceed", "issues": [{"severity": "blocking", "text": "x"}]})


def test_content_ids_unique_and_stable(ws):
    ids = {w.allocate_content_id(f"RM-20261213-1200{i:02d}-ab12") for i in range(30)}
    assert len(ids) == 30 and all(0 < i < 1 << 28 for i in ids)
    assert w.allocate_content_id("RM-20261213-120005-ab12") in ids and len(w._registry()["ids"]) == 30


def test_key_created_once_private_and_never_in_repo(ws):
    k = w.marker_key()
    assert oct(os.stat(k).st_mode & 0o777) == "0o600"
    first = open(k).read()
    assert w.marker_key() == k and open(k).read() == first and len(first.strip()) >= 32


def test_report_lists_conflicts_and_their_resolution(ws):
    v = make_video(ws / "a.mp4")
    job = w.ingest(doc(profile=dict(GOOD, gender=["any", "men"])), v)
    w.submit_analysis(job["id"], {"summary": "s", "observed": "o", "audience_fit": "f", "decision": "proceed", "conflicts_ack": {"gender_any_vs_specific": "user: men only"}})
    txt = open(w.write_report(job["id"]), encoding="utf-8").read()
    assert "Противоречия анкеты" in txt and "user: men only" in txt


# ---- video preparation (decides when the source cannot be marked as it is)
def test_prep_needs_flags_odd_size_and_rotation(ws):
    ok = w.video_facts(make_video(ws / "ok.mp4", size="320x240"))
    assert w.prep_needs(ok) == []
    odd = w.video_facts(make_video(ws / "odd.mp4", size="322x242"))
    assert any("multiple of 8" in x for x in w.prep_needs(odd))
    rot = dict(ok, rotation=-90)
    assert any("rotation" in x for x in w.prep_needs(rot))


def test_prepare_crops_to_multiple_of_8(ws):
    src = make_video(ws / "odd.mp4", size="322x242")
    f = w.video_facts(src)
    out, info = w.prepare_video(src, str(ws / "p.mp4"), f)
    pf = w.video_facts(out)
    assert info["prepared"] and (pf["width"], pf["height"]) == (320, 240)


def test_prepare_applies_rotation_metadata(ws):
    base = make_video(ws / "land.mp4", size="320x240")
    rot = str(ws / "rot.mp4")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-display_rotation", "90", "-i", base, "-c", "copy", rot], check=True)
    f = w.video_facts(rot)
    assert f["rotation"] % 360 != 0
    out, info = w.prepare_video(rot, str(ws / "p.mp4"), f)
    pf = w.video_facts(out)
    assert info["prepared"] and (pf["width"], pf["height"]) == (240, 320) and pf["rotation"] == 0


# ---- the chip stays what it was
def test_chip_files_unchanged_against_lock():
    info = w.chip_info(light=True)
    assert info["integrity"]["changed_files"] == [], info["integrity"]
    assert info["dirty_chip_files"] == []


def test_chip_is_linked_not_copied():
    base = os.path.join(w.ROOT, "chip")
    assert os.path.islink(os.path.join(base, "reelmind_chip"))
    assert os.path.realpath(os.path.join(base, "reelmind_chip")) == os.path.join(w.REPO, "reelmind_chip")
    assert not os.path.exists(os.path.join(w.ROOT, "reelmind_chip"))


def test_user_data_dirs_are_git_ignored():
    r = subprocess.run(["git", "-C", w.REPO, "check-ignore", "REELMIND-WORKSPACE/uploads/x.mp4", "REELMIND-WORKSPACE/.secrets/marker.key", "REELMIND-WORKSPACE/jobs/RM-1/job.json",
                        "REELMIND-WORKSPACE/processed-videos/a/b.mp4", "REELMIND-WORKSPACE/profiles/a.json", "REELMIND-WORKSPACE/reports/a.md"], capture_output=True, text=True)
    assert len(r.stdout.split()) == 6


# ---- end to end with the real chip (small clip, ~1 min)
def test_end_to_end_marks_and_verifies(ws):
    v = make_video(ws / "src.mp4", secs=4, size="320x240", extra=("-f", "lavfi", "-i", "sine=frequency=300:duration=4", "-c:a", "aac", "-shortest"))
    job = w.ingest(doc(), v)
    w.submit_analysis(job["id"], {"summary": "ok", "observed": "test pattern", "audience_fit": "n/a", "decision": "proceed", "chip_params": {"audio": "auto", "pilots": 0}})
    res = w.process(job["id"], progress=lambda m: None)
    out = os.path.join(str(ws), res["output"])
    assert os.path.getsize(out) > 0 and w.load_job(job["id"])["status"] == "done", res
    assert res["verify"]["video_detected"] and res["verify"]["closed_set_accepted"] and res["verify"]["unmarked_false_positive"] is False
    assert "shorter than" in res["audio_note"]          # 4 s of audio is below the chip's 10.4 s audio minimum: reported, not hidden
    assert os.path.exists(os.path.join(str(ws), "reports", job["id"] + ".md"))
    assert not os.path.exists(os.path.join(str(ws), "processed-videos", job["id"], "_prepared.mp4"))
    assert w.sha256_file(os.path.join(str(ws), job["source"]["file"])) == w.sha256_file(v)
