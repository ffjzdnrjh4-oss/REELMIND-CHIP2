"""REELMIND-WORKSPACE core (stdlib only).

Job store, questionnaire validation and the bridge to the EXISTING REELMIND CHIP.
The chip is never imported for modification and never copied: it is run as a subprocess
(`python3 -m reelmind_chip embed|detect`) from the repository root, exactly as a user would.
"""
import datetime as dt
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
DIRS = {k: os.path.join(ROOT, k) for k in ("uploads", "profiles", "jobs", "processed-videos", "reports")}
KEY_FILE = os.path.join(ROOT, ".secrets", "marker.key")
OPTIONS_FILE = os.path.join(ROOT, "config", "profile_options.json")
CHIP_LOCK = os.path.join(ROOT, "chip", "CHIP.lock.json")
REGISTRY = os.path.join(DIRS["jobs"], "_registry.json")

JOB_ID_RE = re.compile(r"^RM-\d{8}-\d{6}-[a-z0-9]{4}$")
VIDEO_EXT = {"mp4", "mov", "m4v", "webm", "mkv", "avi", "3gp"}
STATUSES = ("submitted", "confirmed", "analysing", "needs_clarification", "ready", "processing", "done", "failed")
CHIP_DIRS = ("reelmind_chip",)
EMBED_AUDIO_MIN_S = 10.4        # the chip's own minimum for --audio-db auto (see reelmind_chip/cli.py)
OPTIONAL_PREP_CRF = 12          # near-lossless re-encode, used only when the source cannot be marked as it is


class WorkspaceError(Exception):
    pass


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return default


def write_json(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    os.replace(tmp, path)


def load_options():
    return read_json(OPTIONS_FILE)


# ---------------------------------------------------------------- questionnaire
_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean_text(s, limit):
    s = _CTRL.sub("", str(s or "")).strip()
    return s[:limit]


def normalize_profile(raw):
    """Keep only known fields; unknown option ids are reported by validate_profile, never silently dropped."""
    opts = load_options()
    lim = opts["limits"]["max_text_chars"]
    p = {}
    for q in opts["questions"]:
        if q["type"] == "multi":
            v = raw.get(q["id"], [])
            p[q["id"]] = [str(x) for x in v] if isinstance(v, list) else []
            if q.get("text"):
                p[q["text"]] = clean_text(raw.get(q["text"], ""), lim)
            if q.get("main"):
                p[q["main"]] = clean_text(raw.get(q["main"], ""), 200)
        else:
            p[q["id"]] = clean_text(raw.get(q["id"], ""), lim)
    return p


def validate_profile(p):
    """-> {errors, conflicts, warnings}. errors block the job (missing/invalid answers); conflicts are contradictions that Claude must
    report before processing; warnings are hints (possible mismatch, thin information)."""
    opts = load_options()
    errors, conflicts, warnings = [], [], []

    def add(lst, code, text):
        lst.append({"code": code, "text": text})

    for q in opts["questions"]:
        qid = q["id"]
        if q["type"] == "multi":
            known = {o[0] for o in q["options"]}
            bad = [x for x in p.get(qid, []) if x not in known]
            if bad:
                add(errors, f"{qid}_unknown", f"Q{q['n']}: unknown option(s) {bad}")
            sel = p.get(qid, [])
            has_text = bool(q.get("text") and p.get(q["text"], "").strip())
            if q["required"] and not sel and not has_text:
                add(errors, f"{qid}_missing", f"Q{q['n']} «{q['title']}»: nothing selected")
            if q.get("other") and q["other"] in sel and not p.get(q["text"], "").strip():
                add(warnings, f"{qid}_other_empty", f"Q{q['n']}: «Другое/Другая/Другой» selected but the free-text field is empty")
        else:
            txt = p.get(qid, "").strip()
            if q["required"] and len(txt) < q.get("min_chars", 1):
                add(errors, f"{qid}_missing", f"Q{q['n']} «{q['title']}»: required text is missing or too short")
    g = set(p.get("gender", []))
    if "any" in g and g - {"any"}:
        add(conflicts, "gender_any_vs_specific", "Q1: «Любая аудитория» is selected together with a specific gender")
    goals = set(p.get("goals", []))
    main = p.get("main_goal", "").strip()
    known_goal_labels = {o[0]: o[1] for q in opts["questions"] if q["id"] == "goals" for o in q["options"]}
    if main and main in known_goal_labels and main not in goals:
        add(conflicts, "main_goal_not_selected", f"Q6: main goal «{known_goal_labels[main]}» is not among the selected goals")
    if len(goals) > 5 and not main:
        add(warnings, "many_goals_no_main", "Q6: more than five goals and no main goal: priorities are unclear")
    ages = set(p.get("age", []))
    if ages and ages <= {"13-17"} and "leads_sales" in goals:
        add(warnings, "minors_sales", "Q2/Q6: audience is 13–17 only and a goal is sales/leads: check suitability")
    langs, geo = set(p.get("language", [])), set(p.get("geo", []))
    gtext = p.get("geo_text", "").strip()
    if not gtext:
        hints = {"ka": ({"ge"}, "Georgian"), "tr": ({"tr"}, "Turkish"), "ar": ({"ae", "other_country"}, "Arabic")}
        for lg, (need, name) in hints.items():
            if lg in langs and geo and not (geo & need) and not (langs - {lg}):
                add(warnings, f"lang_geo_{lg}", f"Q3/Q4: only {name} is selected as language but the selected geography does not obviously contain its speakers")
    if len(p.get("description", "").strip()) < 60 and not errors:
        add(warnings, "thin_description", "Q7: the description is short; the analysis will rely mostly on the video itself")
    return {"errors": errors, "conflicts": conflicts, "warnings": warnings}


# ---------------------------------------------------------------- job store
def job_dir(job_id):
    if not JOB_ID_RE.match(str(job_id)):
        raise WorkspaceError(f"invalid job id: {job_id!r}")
    return os.path.join(DIRS["jobs"], job_id)


def load_job(job_id):
    j = read_json(os.path.join(job_dir(job_id), "job.json"))
    if j is None:
        raise WorkspaceError(f"unknown job {job_id}")
    return j


def save_job(job):
    job["updated"] = now()
    write_json(os.path.join(job_dir(job["id"]), "job.json"), job)


def log(job, status, note=""):
    if status not in STATUSES:
        raise WorkspaceError(f"bad status {status}")
    job["status"] = status
    job.setdefault("history", []).append({"ts": now(), "status": status, "note": note})


def list_jobs():
    out = []
    if os.path.isdir(DIRS["jobs"]):
        for d in sorted(os.listdir(DIRS["jobs"])):
            if JOB_ID_RE.match(d) and os.path.exists(os.path.join(DIRS["jobs"], d, "job.json")):
                out.append(load_job(d))
    return out


def ffprobe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", path], capture_output=True, text=True)
    if out.returncode != 0:
        raise WorkspaceError("ffprobe cannot read the file: " + out.stderr.strip()[-300:])
    return json.loads(out.stdout)


def video_facts(path):
    j = ffprobe(path)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    if v is None:
        raise WorkspaceError("no video stream in the file")
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    rot = 0
    for sd in v.get("side_data_list", []) or []:
        if "rotation" in sd:
            rot = int(sd["rotation"])
    if v.get("tags", {}).get("rotate"):
        rot = int(v["tags"]["rotate"])
    num, den = (v.get("avg_frame_rate") or "0/1").split("/")
    fps = float(num) / float(den) if float(den) else 0.0
    rn, rd = (v.get("r_frame_rate") or "0/1").split("/")
    rfps = float(rn) / float(rd) if float(rd) else 0.0
    fmt = j["format"]
    return {"container": fmt.get("format_name"), "duration_s": round(float(fmt.get("duration", 0)), 3), "size_bytes": int(fmt.get("size", 0)),
            "codec": v["codec_name"], "pix_fmt": v.get("pix_fmt"), "width": int(v["width"]), "height": int(v["height"]), "rotation": rot,
            "fps": round(fps, 3), "r_fps": round(rfps, 3), "vfr": bool(fps and rfps and abs(fps - rfps) / rfps > 0.02),
            "audio": ({"codec": a["codec_name"], "sample_rate": int(a.get("sample_rate", 0)), "channels": a.get("channels")} if a else None),
            "audio_duration_s": round(float(a.get("duration") or fmt.get("duration", 0)), 3) if a else 0.0}


def ingest(doc, video_path):
    """Create/refresh a job from the interface's job document and the downloaded original video. The original is stored read-only and
    never overwritten; a second ingest only refreshes confirmation/clarification fields."""
    jid = doc.get("id", "")
    jd = job_dir(jid)
    vid = doc.get("video") or {}
    if not os.path.isfile(video_path):
        raise WorkspaceError("video file not found: " + video_path)
    actual = sha256_file(video_path)
    if vid.get("sha256") and vid["sha256"] != actual:
        raise WorkspaceError("sha256 of the downloaded video does not match the uploaded asset: transfer corrupted")
    if vid.get("size") and int(vid["size"]) != os.path.getsize(video_path):
        raise WorkspaceError("size of the downloaded video does not match the uploaded asset")
    facts = video_facts(video_path)
    prof = normalize_profile(doc.get("profile") or {})
    existing = read_json(os.path.join(jd, "job.json"))
    if existing:
        if existing["source"]["sha256"] != actual:
            raise WorkspaceError("job already exists with a DIFFERENT original video; refusing to overwrite")
        job = existing
    else:
        ext = os.path.splitext(str(vid.get("name", "")))[1].lstrip(".").lower()
        ext = ext if ext in VIDEO_EXT else "mp4"
        up = os.path.join(DIRS["uploads"], jid)
        os.makedirs(up, exist_ok=True)
        dst = os.path.join(up, f"original.{ext}")
        shutil.copyfile(video_path, dst)
        os.chmod(dst, 0o444)
        job = {"id": jid, "created": doc.get("createdAt") or now(), "status": "submitted", "history": [], "content_id": None,
               "source": {"file": os.path.relpath(dst, ROOT), "original_name": clean_text(vid.get("name", ""), 200), "sha256": actual, "facts": facts,
                          "asset_id": vid.get("assetId")}}
        log(job, "submitted", "video + questionnaire received")
    write_json(os.path.join(DIRS["profiles"], jid + ".json"), {"schema": load_options()["schema"], "job": jid, "profile": prof})
    if doc.get("clarification"):
        job["clarification"] = doc["clarification"]
    if doc.get("confirmedAt") and job["status"] == "submitted":
        job["confirmed_at"] = doc["confirmedAt"]
        log(job, "confirmed", "user confirmed in the interface")
    job["validation"] = validate_profile(prof)
    save_job(job)
    write_json(os.path.join(jd, "validation.json"), job["validation"])
    return job


def submit_analysis(job_id, analysis):
    """Claude's written analysis is mandatory before processing. Gate rules:
    - the job must be confirmed by the user;
    - decision 'clarify' -> needs_clarification (questions are shown in the interface);
    - decision 'proceed' needs: no validation errors, every rule-detected conflict acknowledged in `conflicts_ack`,
      no issue with severity 'blocking', a non-empty summary/observed/audience_fit."""
    job = load_job(job_id)
    if job["status"] in ("processing", "done"):
        raise WorkspaceError(f"job is {job['status']}; analysis can no longer change")
    if not job.get("confirmed_at") and not any(h["status"] == "confirmed" for h in job["history"]):
        raise WorkspaceError("job is NOT confirmed by the user: nothing is analysed or processed before confirmation")
    for k in ("summary", "observed", "audience_fit", "decision"):
        if not str(analysis.get(k, "")).strip():
            raise WorkspaceError(f"analysis field '{k}' is required")
    dec = analysis["decision"]
    if dec not in ("proceed", "clarify"):
        raise WorkspaceError("decision must be 'proceed' or 'clarify'")
    val = job.get("validation") or {"errors": [], "conflicts": [], "warnings": []}
    issues = analysis.get("issues", [])
    if dec == "proceed":
        if val["errors"]:
            raise WorkspaceError("validation errors present; cannot proceed: " + "; ".join(e["code"] for e in val["errors"]))
        ack = analysis.get("conflicts_ack", {})
        missing = [c["code"] for c in val["conflicts"] if not str(ack.get(c["code"], "")).strip()]
        if missing:
            raise WorkspaceError("conflicts must be acknowledged (conflicts_ack) or the decision must be 'clarify': " + ", ".join(missing))
        if any(i.get("severity") == "blocking" for i in issues):
            raise WorkspaceError("a blocking issue is listed; decision must be 'clarify'")
    elif not analysis.get("questions"):
        raise WorkspaceError("decision 'clarify' needs at least one question for the user")
    params = analysis.get("chip_params") or {}
    audio = params.get("audio", "auto")
    if audio not in ("auto", "off"):
        raise WorkspaceError("chip_params.audio must be 'auto' or 'off'")
    pilots = float(params.get("pilots", 0.0))
    if not 0.0 <= pilots <= 1.0:
        raise WorkspaceError("chip_params.pilots must be within 0..1")
    analysis = dict(analysis, chip_params={"audio": audio, "pilots": pilots}, analysed_at=now())
    write_json(os.path.join(job_dir(job_id), "analysis.json"), analysis)
    job["analysis"] = {k: analysis.get(k) for k in ("summary", "observed", "audience_fit", "decision", "issues", "questions", "chip_params", "conflicts_ack")}
    log(job, "ready" if dec == "proceed" else "needs_clarification", analysis["summary"][:160])
    save_job(job)
    return job


# ---------------------------------------------------------------- chip bridge
def marker_key():
    """The marker key lives only in .secrets/ (git-ignored, mode 600). It is created once and never printed or committed."""
    if not os.path.exists(KEY_FILE):
        os.makedirs(os.path.dirname(KEY_FILE), exist_ok=True)
        fd = os.open(KEY_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_urlsafe(32) + "\n")
    return KEY_FILE


def _registry():
    return read_json(REGISTRY, {"ids": {}})


def allocate_content_id(job_id):
    reg = _registry()
    for cid, jid in reg["ids"].items():
        if jid == job_id:
            return int(cid)
    used = {int(c) for c in reg["ids"]}
    while True:
        cid = secrets.randbelow((1 << 28) - 1) + 1
        if cid not in used:
            break
    reg["ids"][str(cid)] = job_id
    write_json(REGISTRY, reg)
    return cid


def prep_needs(facts):
    """Reasons the source cannot be given to the chip as it is (the chip reads raw frames at the stored size, needs 8-pixel multiples)."""
    why = []
    if facts["rotation"] % 360:
        why.append(f"rotation metadata {facts['rotation']}°")
    if facts["width"] % 8 or facts["height"] % 8:
        why.append(f"frame size {facts['width']}x{facts['height']} is not a multiple of 8")
    if facts["vfr"]:
        why.append("variable frame rate")
    if facts["pix_fmt"] != "yuv420p":
        why.append(f"pixel format {facts['pix_fmt']}")
    if not (set(facts["container"].split(",")) & {"mov", "mp4", "m4a", "3gp", "3g2", "mj2"}):
        why.append(f"container {facts['container']}")
    return why


def prepare_video(src, dst, facts):
    why = prep_needs(facts)
    if not why:
        return src, {"prepared": False}
    # auto-rotation is applied by ffmpeg; crop removes at most 7 px per axis; near-lossless re-encode; audio copied when it is AAC/MP3.
    vf = "crop=trunc(iw/8)*8:trunc(ih/8)*8"
    fps = facts["fps"] or 30
    acodec = ["-c:a", "copy"] if facts["audio"] and facts["audio"]["codec"] in ("aac", "mp3") else ["-c:a", "aac", "-b:a", "192k"]
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", src, "-vf", vf, "-r", f"{fps}", "-fps_mode", "cfr", "-c:v", "libx264",
           "-preset", "medium", "-crf", str(OPTIONAL_PREP_CRF), "-pix_fmt", "yuv420p", "-map", "0:v:0", "-map", "0:a:0?"] + acodec + ["-movflags", "+faststart", dst]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise WorkspaceError("preparation (ffmpeg) failed: " + r.stderr[-400:])
    return dst, {"prepared": True, "reasons": why, "crf": OPTIONAL_PREP_CRF}


def run_chip(args, key_file, timeout=3600):
    env = dict(os.environ, REELMIND_KEY=open(key_file, encoding="utf-8").readline().rstrip("\r\n"))
    r = subprocess.run([sys.executable, "-m", "reelmind_chip"] + args, cwd=REPO, env=env, capture_output=True, text=True, timeout=timeout)
    return r


def _json_tail(text):
    i = text.find("{")
    return json.loads(text[i:]) if i >= 0 else None


def quality(ref, out):
    """PSNR/SSIM of the marked file against the file that was given to the chip (same size). Objective proxy only; not a perceptual test."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", out, "-i", ref, "-lavfi", "[0:v][1:v]psnr;[0:v][1:v]ssim", "-f", "null", "-"], capture_output=True, text=True)
    m1 = re.search(r"PSNR.*average:([\d.inf]+)", r.stderr)
    m2 = re.search(r"SSIM.*All:([\d.]+)", r.stderr)
    return {"psnr_db": float(m1.group(1)) if m1 and m1.group(1) != "inf" else None, "ssim": float(m2.group(1)) if m2 else None}


def process(job_id, progress=print):
    job = load_job(job_id)
    if job["status"] != "ready":
        raise WorkspaceError(f"job status is '{job['status']}', not 'ready': confirmation and Claude's analysis must precede processing")
    analysis = read_json(os.path.join(job_dir(job_id), "analysis.json"))
    if not analysis or analysis.get("decision") != "proceed":
        raise WorkspaceError("no analysis with decision 'proceed'")
    key = marker_key()
    cid = allocate_content_id(job_id)
    job["content_id"] = cid
    log(job, "processing", f"content id {cid}")
    save_job(job)
    out_dir = os.path.join(DIRS["processed-videos"], job_id)
    os.makedirs(out_dir, exist_ok=True)
    src = os.path.join(ROOT, job["source"]["file"])
    res = {"job": job_id, "content_id": cid, "started": now()}
    try:
        facts = job["source"]["facts"]
        prepared, prep = prepare_video(src, os.path.join(out_dir, "_prepared.mp4"), facts)
        res["prepare"] = prep
        pf = video_facts(prepared)
        params = analysis["chip_params"]
        out = os.path.join(out_dir, f"{job_id}_marked.mp4")
        args = ["embed", prepared, out, "--id", str(cid), "--key-file", key]
        audio_mode = "off"
        if params["audio"] == "auto" and pf["audio"] and pf["audio_duration_s"] >= EMBED_AUDIO_MIN_S:
            args += ["--audio-db", "auto"]
            audio_mode = "auto"
        elif params["audio"] == "auto":
            res["audio_note"] = "audio channel NOT marked: " + ("no audio stream" if not pf["audio"] else f"audio shorter than the chip minimum {EMBED_AUDIO_MIN_S} s")
        if params["pilots"] > 0:
            args += ["--pilots", str(params["pilots"])]
        progress("embedding (existing chip CLI): " + " ".join(a if a != key else "<key-file>" for a in args[:4]))
        r = run_chip(args, key)
        if r.returncode != 0 and audio_mode == "auto":
            res["audio_note"] = "audio marking refused by the chip (" + (r.stderr.strip().splitlines() or ["?"])[-1][:200] + "); video-only marker applied"
            args = [a for a in args if a not in ("--audio-db", "auto")]
            r = run_chip(args, key)
            audio_mode = "off"
        if r.returncode != 0:
            raise WorkspaceError("chip embed failed: " + (r.stderr.strip()[-500:] or r.stdout[-500:]))
        res["embed"] = _json_tail(r.stdout)
        res["audio_marked"] = audio_mode == "auto"
        # --- verification (independent of the embed run): decode + closed-set, negative control on the unmarked file, integrity, quality
        ids = os.path.join(out_dir, "_ids.txt")
        reg = _registry()
        with open(ids, "w") as f:
            f.write("\n".join(sorted(reg["ids"])) + "\n")
        progress("verifying: blind + closed-set decode of the marked file")
        d = run_chip(["detect", out, "--key-file", key, "--ids", ids] + (["--audio"] if audio_mode == "auto" else []), key)
        dj = _json_tail(d.stdout) if d.returncode == 0 else None
        if dj is None:
            raise WorkspaceError("chip detect failed: " + d.stderr.strip()[-400:])
        vj = dj.get("video", dj)
        res["verify"] = {"video_detected": bool(vj.get("detected")) and vj.get("content_id") == cid, "closed_set_accepted": bool((vj.get("closed_set") or {}).get("accepted")) and (vj.get("closed_set") or {}).get("id") == cid,
                         "video_z": vj.get("mean_abs_z"), "audio_detected": (bool(dj["audio"].get("detected")) and dj["audio"].get("content_id") == cid) if "audio" in dj else None}
        progress("negative control: decoding the UNMARKED prepared file")
        n = run_chip(["detect", prepared, "--key-file", key, "--ids", ids], key)
        nj = _json_tail(n.stdout) if n.returncode == 0 else None
        res["verify"]["unmarked_false_positive"] = None if nj is None else bool(nj.get("detected")) or bool((nj.get("closed_set") or {}).get("accepted"))
        of = video_facts(out)
        res["verify"]["output"] = {"duration_s": of["duration_s"], "size_bytes": of["size_bytes"], "width": of["width"], "height": of["height"], "fps": of["fps"], "audio": bool(of["audio"]),
                                   "playable_probe": True, "size_ratio_vs_prepared": round(of["size_bytes"] / max(1, pf["size_bytes"]), 2),
                                   "duration_delta_s": round(of["duration_s"] - pf["duration_s"], 3), "same_size_as_prepared": (of["width"], of["height"]) == (pf["width"], pf["height"])}
        res["quality"] = quality(prepared, out)
        res["output"] = os.path.relpath(out, ROOT)
        res["output_sha256"] = sha256_file(out)
        ok = res["verify"]["video_detected"] and res["verify"]["closed_set_accepted"] and res["verify"]["unmarked_false_positive"] is not True
        res["finished"] = now()
        for tmp in ("_prepared.mp4", "_ids.txt"):
            p = os.path.join(out_dir, tmp)
            if os.path.exists(p):
                os.remove(p)
        write_json(os.path.join(job_dir(job_id), "result.json"), res)
        job["result"] = {k: res.get(k) for k in ("output", "output_sha256", "verify", "quality", "audio_marked", "audio_note", "prepare")}
        log(job, "done" if ok else "failed", "marker recovered from the marked file" if ok else "verification failed: the marker was not recovered cleanly")
        save_job(job)
        write_report(job_id)
        return res
    except Exception as e:
        res["error"] = str(e)
        write_json(os.path.join(job_dir(job_id), "result.json"), res)
        log(job, "failed", str(e)[:300])
        save_job(job)
        write_report(job_id)
        raise


def write_report(job_id):
    job = load_job(job_id)
    prof = read_json(os.path.join(DIRS["profiles"], job_id + ".json"), {}).get("profile", {})
    res = read_json(os.path.join(job_dir(job_id), "result.json"), {})
    an = read_json(os.path.join(job_dir(job_id), "analysis.json"), {})
    chip = chip_info(light=True)
    opts = {q["id"]: {o[0]: o[1] for o in q.get("options", [])} for q in load_options()["questions"]}
    lab = lambda qid: ", ".join(opts[qid].get(x, x) for x in prof.get(qid, [])) or "—"
    f = job["source"]["facts"]
    v = res.get("verify", {})
    L = [f"# Отчёт по заданию {job_id}", "",
         f"Статус: **{job['status']}** · content id (маркер): `{job.get('content_id')}` · чип: коммит `{chip['commit'][:7]}`, payload v{chip['payload_version']}, {chip['integrity']['summary']}", "",
         "## Исходное видео", f"`{job['source']['original_name']}` · {f['container']} · {f['codec']} · {f['width']}×{f['height']} · {f['fps']} fps · {f['duration_s']} с · {f['size_bytes']} байт · аудио: {f['audio']['codec'] if f['audio'] else 'нет'}",
         f"sha256: `{job['source']['sha256']}`", "",
         "## Target Profile", f"- Аудитория: {lab('gender')}", f"- Возраст: {lab('age')}", f"- География: {lab('geo')}" + (f" ({prof.get('geo_text')})" if prof.get("geo_text") else ""),
         f"- Язык: {lab('language')}" + (f" ({prof.get('language_text')})" if prof.get("language_text") else ""), f"- Интересы: {lab('topics')}" + (f" ({prof.get('topics_text')})" if prof.get("topics_text") else ""),
         f"- Цели: {lab('goals')}" + (f"; главная: {opts['goals'].get(prof.get('main_goal'), prof.get('main_goal'))}" if prof.get("main_goal") else ""),
         f"- Описание: {prof.get('description', '')}", f"- Дополнительно: {prof.get('extra') or '—'}", "",
         "## Противоречия анкеты и как они сняты"] + ([f"- {c['text']} → {(an.get('conflicts_ack') or {}).get(c['code'], 'НЕ разрешено')}" for c in job.get("validation", {}).get("conflicts", [])] or ["- не обнаружено"]) \
        + ([f"- Ответ пользователя на уточнение: {job['clarification']['text']}"] if job.get("clarification", {}).get("text") else []) + ["",
         "## Анализ Claude (до обработки)", f"**Содержание видео:** {an.get('observed', '—')}", "", f"**Соответствие аудитории:** {an.get('audience_fit', '—')}", "", f"**Вывод:** {an.get('summary', '—')}"]
    for i in an.get("issues", []):
        L.append(f"- [{i.get('severity')}] {i.get('text')}")
    L += ["", "## Что передано чипу", f"- Маркер: content id `{job.get('content_id')}` (28 бит; по нему реестр связывает файл с этим заданием и профилем)", f"- Параметры: стандартные рабочие (strength 8, floor 0.05), пилоты {an.get('chip_params', {}).get('pilots', 0)}, аудио: " +
          ("размечено (auto)" if res.get("audio_marked") else "не размечено") + (f" — {res['audio_note']}" if res.get("audio_note") else ""),
          "- Анкета **не** меняет внутренний алгоритм чипа: она определяет решение «обрабатывать / уточнить», параметры запуска и запись в реестре."]
    if res.get("prepare", {}).get("prepared"):
        L.append(f"- Подготовка файла перед маркировкой: {', '.join(res['prepare']['reasons'])} (почти без потерь, CRF {res['prepare']['crf']})")
    L += ["", "## Проверка результата"]
    if v:
        L += [f"- Маркер найден слепым детектором: **{v.get('video_detected')}** (z={v.get('video_z')})", f"- Closed-set идентификация: **{v.get('closed_set_accepted')}**",
              f"- Ложное срабатывание на немаркированной копии: **{v.get('unmarked_false_positive')}**", f"- Аудио-маркер найден: {v.get('audio_detected')}",
              f"- Качество (PSNR/SSIM к исходнику для чипа): {res.get('quality')}", f"- Выходной файл: {v.get('output')}"]
    if res.get("error"):
        L.append(f"- **Ошибка:** {res['error']}")
    L += ["", "## Ограничения", "- Это локальная проверка (H0–H2): маркер записан и читается нашим детектором. Влияние на рекомендации Instagram **не доказано** (H3–H5 не проверялись).",
          "- Видимость/слышимость маркера не проверялась на людях; PSNR/SSIM — только объективная оценка.", "- Instagram пересжимает видео; устойчивость к его конвейеру не проверена."]
    path = os.path.join(DIRS["reports"], job_id + ".md")
    os.makedirs(DIRS["reports"], exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
    return path


# ---------------------------------------------------------------- chip description (read-only)
def _git(*a):
    r = subprocess.run(["git", "-C", REPO] + list(a), capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def chip_files():
    out = []
    for d in CHIP_DIRS:
        base = os.path.join(REPO, d)
        for fn in sorted(os.listdir(base)):
            if fn.endswith(".py"):
                p = os.path.join(base, fn)
                with open(p, encoding="utf-8") as f:
                    txt = f.read()
                doc = re.match(r'\s*"""(.*?)(?:"""|\n)', txt, re.S)
                out.append({"path": f"{d}/{fn}", "sha256": sha256_file(p), "lines": txt.count("\n") + 1, "bytes": len(txt.encode()), "doc": (doc.group(1).strip().splitlines() or [""])[0][:160] if doc else ""})
    return out


def chip_info(light=False):
    files = chip_files()
    lock = read_json(CHIP_LOCK)
    changed = []
    if lock:
        locked = {f["path"]: f["sha256"] for f in lock["files"]}
        cur = {f["path"]: f["sha256"] for f in files}
        changed = sorted([p for p in locked if cur.get(p) != locked[p]] + [p for p in cur if p not in locked])
    integrity = {"locked_commit": lock["commit"] if lock else None, "changed_files": changed,
                 "summary": ("без изменений с момента интеграции (%d файлов, sha256)" % len(files)) if lock and not changed else (f"ИЗМЕНЁН: {len(changed)} файл(ов)" if lock else "lock-файл отсутствует")}
    info = {"name": "REELMIND CHIP", "commit": _git("rev-parse", "HEAD"), "branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
            "dirty_chip_files": [l[3:] for l in _git("status", "--porcelain", "--", "reelmind_chip").splitlines()],
            "payload_version": 1, "spec": "MARKER_SPECIFICATION, revision 6 (SPEC_VERSION 1)", "integrity": integrity,
            "entry": "python3 -m reelmind_chip {embed,detect,preflight,autotune}", "files": files}
    if not light:
        info["generated"] = now()
    return info
