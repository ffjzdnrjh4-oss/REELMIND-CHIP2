"""REELMIND PROFILE COMPILER - an intelligent layer OVER the existing chip (no new marker, no payload change).

    python3 -m reelmind_chip profile --video input.mp4 --profile target_profile.json --out output/ --key-file KEY

What it does, in order (every step is recorded in `<out>/<JOB>/profile.json`):
  1. analyse the video (duration, size, fps, aspect, codecs, audio) and refuse unusable input;
  2. read the Target Profile completely (answers AND free-text comments), validate it, cross-check the comments against the measured video, and refuse
     to continue while errors or un-acknowledged contradictions exist;
  3. choose the chip configuration by documented rules that use ONLY existing chip capabilities and the measured video facts (the rules are written
     into profile.json with their evidence; if no mode fits, it says so and stops);
  4. run the existing encoder (`cli.embed`), then verify the RESULT: blind and closed-set decode by the chip, the clean-room independent decoder, a negative
     control on the unmarked source, source file untouched, video/audio integrity, quality guards;
  5. write report.json / report.md. SUCCESS means the marker was recovered by an independent decoder and the decoded id equals the job's id - not that
     the encoder exited normally.

What it does NOT do: the audience answers never enter the 48-bit payload and never change the marker algorithm (no rule links them: none is evidenced);
a recovered marker is local-lab evidence H0-H2 only - nothing here shows that Instagram reads, ingests or ranks on it (H3-H5 untested).
Exit codes: 0 verified, 1 processed but verification failed, 2 refused (input/config error)."""
import argparse
import datetime as dt
import hashlib
import json
import os
import platform
import re
import secrets
import shutil
import subprocess
import sys
import time

from . import __version__, cli, payload, target_profile, video_io

SCHEMA = "reelmind.job-profile.v1"
JOB_ID_RE = re.compile(r"^RM-\d{8}-\d{6}-[a-z0-9]{4}$")
AUDIO_MIN_S = 10.4                 # the chip's own minimum for the audio marker (cli._auto_audio_level)
MIN_FRAMES = 12                    # below this the video cannot be assessed (no evidence for shorter clips; lab clips are 2-12 s)
PILOT_MIN_PIXELS = 640 * 384       # smallest canvas on which pilots were exercised (tests/test_cli.py); smaller canvases failed to sync in the hardening test
PREP_CRF = 12                      # near-lossless crop used only when the frame size is not a multiple of 8
CRITERIA = {"min_psnr_db": 35.0, "min_ssim": 0.95, "max_size_ratio_warn": 3.0, "duration_tolerance_s": 0.25}   # sanity guards against gross damage, not perceptual claims


class CompilerError(Exception):
    """The job cannot run (missing/invalid input, invalid configuration, unresolved contradiction). Nothing was embedded."""


def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def write_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write("\n")
    os.replace(tmp, path)


def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


# ---------------------------------------------------------------- 1. video analysis
def analyse_video(path):
    """Measured facts about the input (raises video_io.VideoError for unusable input). `frames` is an exact count (decoded), not container metadata."""
    info = video_io.probe(path)
    frames = count_frames(path)
    w, h = info["width"], info["height"]
    g = _gcd(w, h)
    facts = {k: info[k] for k in ("width", "height", "stored_width", "stored_height", "rotation", "fps", "r_fps", "vfr", "codec", "profile", "pix_fmt",
                                  "video_bitrate", "duration", "size_bytes", "container")}
    facts.update({"frames": frames, "aspect": f"{w // g}:{h // g}", "orientation": "portrait" if h > w else ("landscape" if w > h else "square"),
                  "frame_size_multiple_of_8": w % 8 == 0 and h % 8 == 0, "audio": info["audio"]})
    return facts


def _gcd(a, b):
    while b:
        a, b = b, a % b
    return max(a, 1)


def count_frames(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    try:
        return int(r.stdout.strip().split(",")[0])
    except (ValueError, IndexError):
        raise video_io.VideoError(f"cannot count the frames of {path}: {r.stderr.strip()[-200:]}")


# ---------------------------------------------------------------- 3. configuration choice
def choose_config(facts, args):
    """-> (chip_config, decisions). Pure function of the measured facts and explicit user options; every decision records its rule and evidence.
    Raises CompilerError when no existing mode can serve the file."""
    dec, warns = [], []

    def note(key, value, rule, evidence):
        dec.append({"param": key, "value": value, "rule": rule, "evidence": evidence})

    w, h, dur = facts["width"], facts["height"], facts["duration"]
    if facts["frames"] < MIN_FRAMES:
        raise CompilerError(f"the video has only {facts['frames']} frame(s); fewer than {MIN_FRAMES} cannot be marked and verified reliably (lab clips are 2-12 s)")
    cfg = {"video": {"method": "ss", "strength": float(args.strength), "floor": float(args.floor), "n_pos": 10, "band": "mid", "fec": "rate-1/2 K=7 soft Viterbi",
                     "payload": "v1 48 bit = 4 bit version | 28 bit content id | CRC-16 (unchanged)"}}
    note("video.strength/floor", [cfg["video"]["strength"], cfg["video"]["floor"]],
         "chip defaults unless overridden on the command line" if (args.strength, args.floor) == (cli.DEFAULT["strength"], cli.DEFAULT["floor"]) else "user override",
         "cli.DEFAULT; docs/MARKER_SPECIFICATION.md")
    # frame size
    prep = None
    if not facts["frame_size_multiple_of_8"]:
        w8, h8 = w // 8 * 8, h // 8 * 8
        if args.no_prepare:
            raise CompilerError(f"frame size {w}x{h} is not a multiple of 8 (the chip's block grid) and --no-prepare forbids cropping; no existing mode can mark this file")
        if w8 < 64 or h8 < 64:
            raise CompilerError(f"frame size {w}x{h} is too small to be cropped to a multiple of 8")
        prep = {"action": "crop", "from": [w, h], "to": [w8, h8], "removed_px": [w - w8, h - h8], "crf": PREP_CRF,
                "note": "at most 7 px are cut from the right/bottom edge; the picture is not rescaled; the marked file is compared against this prepared copy"}
        note("prepare", prep, "the chip's embed needs frame sizes divisible by 8 (video_io/embed raises otherwise)", "cli.embed (SystemExit on odd sizes)")
    cfg["prepare"] = prep
    cw, ch = (prep["to"] if prep else [w, h])
    cfg["canvas"] = [cw, ch]
    # audio
    a = facts["audio"]
    if args.audio == "off":
        cfg["audio"] = {"enabled": False, "reason": "disabled by --audio off"}
    elif not a:
        cfg["audio"] = {"enabled": False, "reason": "the file has no audio stream"}
    elif (a.get("duration") or 0) < AUDIO_MIN_S:
        cfg["audio"] = {"enabled": False, "reason": f"audio lasts {(a.get('duration') or 0):.1f} s; the audio marker needs >= {AUDIO_MIN_S} s (one 10.4 s layout); the video channel carries the payload"}
        warns.append(cfg["audio"]["reason"])
    else:
        cfg["audio"] = {"enabled": True, "mode": "auto", "db": "auto (closed-loop on the first 14 s; may refuse an UNSUITABLE host)", "codec_out": "aac 128k",
                        "reason": "audio present and long enough"}
    note("audio", cfg["audio"], "audio marker only when >= 10.4 s of audio exists (otherwise cli raises)", "EXP-034/036/040; cli._mux_marked_audio")
    # pilots
    pv = str(args.pilots).lower()
    if pv in ("off", "0", "0.0"):
        cfg["pilots"] = {"enabled": False, "reason": "off (opt-in: pilots cost visibility proxy and file size)"}
    else:
        if pv == "auto":
            if cw * ch < PILOT_MIN_PIXELS:
                cfg["pilots"] = {"enabled": False, "reason": f"auto: canvas {cw}x{ch} is smaller than {PILOT_MIN_PIXELS} px; pilots were not exercised below 640x384 and failed to sync on 320x192"}
            elif dur >= 8:
                cfg["pilots"] = {"enabled": True, "amplitude": 0.45, "k": 12, "sync_frames": 200, "reason": "auto: clip >= 8 s -> 0.45 with 200 sync frames (EXP-048)"}
            else:
                cfg["pilots"] = {"enabled": True, "amplitude": 0.6, "k": 12, "sync_frames": 200, "reason": "auto: clip < 8 s -> 0.6 (EXP-043/046)"}
        else:
            try:
                amp = float(pv)
            except ValueError:
                raise CompilerError(f"--pilots must be off, auto or a number, got {args.pilots!r}")
            if not 0 < amp <= 3.0:
                raise CompilerError(f"--pilots amplitude {amp} is outside (0, 3.0]")
            cfg["pilots"] = {"enabled": True, "amplitude": amp, "k": 12, "sync_frames": 200, "reason": "user value"}
    note("pilots", cfg["pilots"], "pilots are opt-in; auto picks the measured amplitude for the clip length", "EXP-043/046/048; unvalidated visibility proxy")
    # export
    if not 0 <= args.crf <= 40:
        raise CompilerError(f"--crf {args.crf} is outside 0..40")
    cfg["export"] = {"container": "mp4 (+faststart)", "video_codec": "libx264", "crf": int(args.crf), "preset": "medium", "pix_fmt": "yuv420p",
                     "audio": "aac 128k (marked)" if cfg["audio"]["enabled"] else ("source audio stream copied unchanged" if a else "none")}
    note("export", cfg["export"], "encoder defaults (video_io.write_video)", "crf 18 is the chip's default; a lower crf costs size, a higher one weakens the marker")
    cfg["workers"] = args.workers
    cfg["verification"] = {"robustness_proxies": list(ROBUSTNESS) if args.robustness else []}
    # honest statement about the Target Profile
    note("target_profile -> marker", None, "no rule: no experiment links audience answers to any marker parameter, so none is applied",
         "the profile is stored as metadata and used for validation only; the 28-bit id is linked to it via registry.json, not via the payload")
    return cfg, dec, warns


ROBUSTNESS = ("x264_crf33", "scale75_crf28")


# ---------------------------------------------------------------- ids and registry
def new_job_id(out_root, wanted=None):
    if wanted:
        if not JOB_ID_RE.match(wanted):
            raise CompilerError(f"--job-id must look like RM-YYYYMMDD-HHMMSS-xxxx, got {wanted!r}")
        return wanted
    for _ in range(20):
        jid = dt.datetime.now(dt.timezone.utc).strftime("RM-%Y%m%d-%H%M%S-") + secrets.token_hex(2)
        if not os.path.exists(os.path.join(out_root, jid)):
            return jid
    raise CompilerError("could not allocate a free job id")


def allocate_content_id(job_id, video_sha, registry):
    """28-bit id, deterministic from (job id, video hash) so a rerun reproduces it; re-salted on a collision with a different job."""
    used = {int(c): v for c, v in registry.get("ids", {}).items()}
    for salt in range(1000):
        d = hashlib.sha256(f"reelmind-content-id|{job_id}|{video_sha}|{salt}".encode()).digest()
        cid = int.from_bytes(d[:4], "big") % ((1 << 28) - 1) + 1
        if cid not in used or used[cid].get("job_id") == job_id:
            return cid
    raise CompilerError("could not allocate a content id")


def decoy_ids(job_id, cid, registry, n=15):
    out, i = [], 0
    pool = [int(c) for c in registry.get("ids", {}) if int(c) != cid][:n // 2]
    while len(pool) + len(out) < n:
        d = hashlib.sha256(f"reelmind-decoy|{job_id}|{i}".encode()).digest()
        v = int.from_bytes(d[:4], "big") % ((1 << 28) - 1) + 1
        if v != cid and v not in pool and v not in out:
            out.append(v)
        i += 1
    return [cid] + pool + out


# ---------------------------------------------------------------- environment record
def encoder_record():
    here = os.path.dirname(os.path.abspath(__file__))
    repo = os.path.dirname(here)
    files = sorted(f for f in os.listdir(here) if f.endswith(".py"))
    h = hashlib.sha256()
    for f in files:
        h.update(f.encode()); h.update(sha256_file(os.path.join(here, f)).encode())
    rec = {"chip_version": __version__, "chip_files": len(files), "chip_sha256": h.hexdigest(), "python": platform.python_version()}

    def git(*a):
        try:
            return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True, timeout=20).stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            return ""
    rec["git_commit"] = git("rev-parse", "HEAD") or None
    rec["git_dirty"] = bool(git("status", "--porcelain", "--", "reelmind_chip")) if rec["git_commit"] else None
    try:
        import numpy
        rec["numpy"] = numpy.__version__
    except ImportError:
        pass
    try:
        rec["ffmpeg"] = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0]
    except (OSError, IndexError):
        rec["ffmpeg"] = None
    return rec


def key_fingerprint(key):
    return hashlib.sha256(b"reelmind-key-id|" + key.encode()).hexdigest()[:8]


# ---------------------------------------------------------------- media helpers
def _ffmpeg(*args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", *args], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("ffmpeg failed: " + r.stderr.strip()[-400:])


def prepare_source(src, dst, prep):
    w, h = prep["to"]
    _ffmpeg("-i", src, "-vf", f"crop={w}:{h}:0:0", "-c:v", "libx264", "-preset", "medium", "-crf", str(prep["crf"]), "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", dst)


def quality(ref, out):
    res = {}
    for name, flt, rx in (("psnr_db", "psnr", r"average:([\d.]+|inf)"), ("ssim", "ssim", r"All:([\d.]+)")):
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", out, "-i", ref, "-lavfi", flt, "-f", "null", "-"], capture_output=True, text=True)
        m = re.search(rx, r.stderr)
        res[name] = (float("inf") if m and m.group(1) == "inf" else float(m.group(1))) if m else None
    return res


# ---------------------------------------------------------------- 4. verification
def verify(src, out, key, cid, cfg, facts_src, ids, canvas, t_embed):
    """Independent re-measurement of the delivered file. -> (checks list, details). A check is {name, ok, required, value/detail}."""
    checks, det = [], {}

    def add(name, ok, detail, required=True):
        checks.append({"name": name, "ok": bool(ok), "required": required, "detail": detail})

    t = time.time()
    # video integrity
    try:
        oi = video_io.probe(out)
        nout = count_frames(out)
    except video_io.VideoError as e:
        add("output_decodable", False, str(e))
        return checks, det
    add("output_decodable", True, f"{oi['width']}x{oi['height']}, {nout} frames, {oi['duration']:.2f} s")
    add("frame_size_preserved", [oi["width"], oi["height"]] == list(canvas), {"output": [oi["width"], oi["height"]], "expected": list(canvas)})
    add("frame_count_preserved", nout == facts_src["frames_used"], {"output": nout, "source": facts_src["frames_used"]})
    add("duration_preserved", abs(oi["duration"] - facts_src["duration_used"]) <= CRITERIA["duration_tolerance_s"], {"output_s": round(oi["duration"], 3), "source_s": round(facts_src["duration_used"], 3)})
    src_audio = facts_src["audio"]
    if src_audio:
        out_a = oi["audio"]
        add("audio_stream_present", bool(out_a), {"source": src_audio["codec"], "output": out_a and out_a["codec"]})
        if out_a:
            add("audio_duration_preserved", abs((out_a.get("duration") or 0) - (src_audio.get("duration") or 0)) <= 0.5, {"output_s": out_a.get("duration"), "source_s": src_audio.get("duration")})
    else:
        add("audio_absent_as_in_source", oi["audio"] is None, {"output_has_audio": oi["audio"] is not None})
    q = quality(src, out)
    det["quality"] = q
    add("quality_psnr", q["psnr_db"] is not None and q["psnr_db"] >= CRITERIA["min_psnr_db"], {"psnr_db": q["psnr_db"], "min": CRITERIA["min_psnr_db"]})
    add("quality_ssim", q["ssim"] is not None and q["ssim"] >= CRITERIA["min_ssim"], {"ssim": q["ssim"], "min": CRITERIA["min_ssim"]})
    ratio = os.path.getsize(out) / max(os.path.getsize(src), 1)
    det["size_ratio"] = round(ratio, 3)
    add("size_ratio", ratio <= CRITERIA["max_size_ratio_warn"], {"output_over_source": round(ratio, 3), "warn_above": CRITERIA["max_size_ratio_warn"]}, required=False)
    det["t_integrity_s"] = round(time.time() - t, 2)

    # chip detector: blind + closed set (one pass)
    t = time.time()
    dv = cli.detect(out, key, cfg["video"]["strength"], cfg["video"]["floor"], canvas=tuple(canvas), n_pos=cfg["video"]["n_pos"], band=cfg["video"]["band"], ids=ids)
    det["chip_video"] = dv
    add("chip_blind_decode", dv["detected"], {"content_id": dv.get("content_id"), "mean_abs_z": dv.get("mean_abs_z")})
    add("chip_payload_crc_and_id", bool(dv["detected"]) and dv.get("content_id") == cid, {"decoded": dv.get("content_id"), "job": cid, "crc": "checked inside the decoder (CRC-16 + version)"})
    cs = dv["closed_set"]
    add("chip_closed_set", bool(cs["accepted"]) and cs["id"] == cid, {"id": cs["id"], "accepted": cs["accepted"], "score": cs["score"], "threshold": cs["threshold"]})
    det["t_chip_decode_s"] = round(time.time() - t, 2)

    # independent decoder
    from . import independent_check
    t = time.time()
    ind = independent_check.run(out, key, canvas, audio=cfg["audio"]["enabled"])
    det["independent"] = ind
    if "error" in ind:
        add("independent_video_decode", False, ind["error"])
    else:
        iv = ind["video"]
        add("independent_video_decode", bool(iv["detected"]) and iv["content_id"] == cid, {"detected": iv["detected"], "content_id": iv["content_id"], "job": cid, "decoder": "clean-room (EXP-041b)"})
        if cfg["audio"]["enabled"]:
            ia = ind.get("audio") or {}
            add("independent_audio_decode", bool(ia.get("detected")) and ia.get("content_id") == cid, {"detected": ia.get("detected"), "content_id": ia.get("content_id"), "job": cid})
    det["t_independent_s"] = round(time.time() - t, 2)

    # chip audio
    if cfg["audio"]["enabled"]:
        t = time.time()
        da = cli.detect_audio(out, key)
        det["chip_audio"] = da
        add("chip_audio_decode", bool(da.get("detected")) and da.get("content_id") == cid, {"detected": da.get("detected"), "content_id": da.get("content_id"), "mean_abs_z": da.get("mean_abs_z")})
        det["t_chip_audio_s"] = round(time.time() - t, 2)

    # negative control on the unmarked source
    t = time.time()
    nv = cli.detect(src, key, cfg["video"]["strength"], cfg["video"]["floor"], canvas=tuple(canvas), n_pos=cfg["video"]["n_pos"], band=cfg["video"]["band"], ids=ids)
    det["negative_control_chip"] = nv
    add("negative_control_chip", (not nv["detected"]) and not nv["closed_set"]["accepted"], {"detected": nv["detected"], "closed_set_accepted": nv["closed_set"]["accepted"]})
    if "error" not in ind:
        ni = independent_check.run(src, key, canvas, audio=False)
        det["negative_control_independent"] = ni
        add("negative_control_independent", "video" in ni and not ni["video"]["detected"], ni.get("video") or ni)
    det["t_negative_control_s"] = round(time.time() - t, 2)

    # pilots: the geometry route must also read the delivered file
    if cfg["pilots"]["enabled"]:
        t = time.time()
        g = cli.detect(out, key, cfg["video"]["strength"], cfg["video"]["floor"], canvas=tuple(canvas), n_pos=cfg["video"]["n_pos"], band=cfg["video"]["band"], geometry=True,
                       ids=ids, pilot_k=cfg["pilots"]["k"], sync_frames=cfg["pilots"]["sync_frames"], plain_fallback=False)
        det["chip_geometry"] = {k: g.get(k) for k in ("sync", "detected", "content_id", "mean_abs_z", "route")}
        add("pilot_route_decode", bool(g.get("sync")) and bool(g.get("detected")) and g.get("content_id") == cid, det["chip_geometry"])
        det["t_geometry_s"] = round(time.time() - t, 2)

    # robustness proxies (informational, local re-encodes only)
    if cfg["verification"]["robustness_proxies"]:
        from . import transforms
        det["robustness"] = {}
        with_tmp = os.path.join(os.path.dirname(out), ".robust")
        os.makedirs(with_tmp, exist_ok=True)
        try:
            for name in cfg["verification"]["robustness_proxies"]:
                t = time.time()
                tf = os.path.join(with_tmp, name + ".mp4")
                try:
                    transforms.apply(transforms.CATALOG[name], out, tf)
                    d = cli.detect(tf, key, cfg["video"]["strength"], cfg["video"]["floor"], canvas=tuple(canvas), n_pos=cfg["video"]["n_pos"], band=cfg["video"]["band"], ids=ids)
                    det["robustness"][name] = {"detected": d["detected"], "id_ok": d.get("content_id") == cid, "closed_set_ok": d["closed_set"]["accepted"] and d["closed_set"]["id"] == cid,
                                               "mean_abs_z": d.get("mean_abs_z"), "sec": round(time.time() - t, 1)}
                except Exception as e:                                     # a failing proxy is recorded, it does not abort the job
                    det["robustness"][name] = {"error": str(e)[:200]}
                add("robustness_" + name, det["robustness"][name].get("closed_set_ok", False), det["robustness"][name], required=False)
        finally:
            shutil.rmtree(with_tmp, ignore_errors=True)
    return checks, det


# ---------------------------------------------------------------- the job
def compile_job(args):
    """Run one job. Returns (exit_code, profile dict). Raises CompilerError for refusals (nothing embedded, nothing written except nothing)."""
    t_all = time.time()
    timings = {}
    # ---- inputs
    if not os.path.isfile(args.video):
        raise CompilerError(f"video not found: {args.video}")
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise CompilerError(f"{tool} is not installed")
    try:
        key = cli.resolve_key(args.key, args.key_file)
    except SystemExit as e:
        raise CompilerError(str(e))
    except OSError as e:
        raise CompilerError(f"cannot read the key file: {e}")
    if len(key) < 8:
        raise CompilerError("the key must be at least 8 characters (use a long random string)")
    try:
        raw = target_profile.read_profile_file(args.profile)
    except target_profile.ProfileError as e:
        raise CompilerError(str(e))
    out_root = os.path.abspath(args.out)
    try:
        os.makedirs(out_root, exist_ok=True)
        probe_file = os.path.join(out_root, ".write-test")
        open(probe_file, "w").close(); os.remove(probe_file)
    except OSError as e:
        raise CompilerError(f"the output directory is not writable: {e}")

    t = time.time()
    try:
        facts = analyse_video(args.video)
    except video_io.VideoError as e:
        raise CompilerError(str(e))
    timings["analyse_s"] = round(time.time() - t, 2)
    video_sha = sha256_file(args.video)

    # ---- Target Profile
    answers = target_profile.normalize(raw)
    val = target_profile.validate(answers)
    cross = target_profile.check_against_video(answers, facts)
    conflicts = val["conflicts"] + cross["conflicts"]
    warnings = val["warnings"] + cross["warnings"]
    if val["errors"]:
        raise CompilerError("the Target Profile is incomplete or invalid:\n  - " + "\n  - ".join(f"[{e['code']}] {e['text']}" for e in val["errors"]))
    if conflicts and not args.ack_conflicts:
        raise CompilerError("the Target Profile contradicts itself or the video; resolve it or rerun with --ack-conflicts after reading:\n  - "
                            + "\n  - ".join(f"[{c['code']}] {c['text']}" for c in conflicts))

    # ---- configuration
    cfg, decisions, cfg_warnings = choose_config(facts, args)
    warnings = warnings + [{"code": "config", "text": w} for w in cfg_warnings]
    if facts["vfr"]:
        warnings.append({"code": "vfr", "text": "variable frame rate: frames are re-timed to the average rate by the encoder; the frame count and duration are verified after embedding"})
    if facts["duration"] < 2:
        warnings.append({"code": "short", "text": "clips under 2 s are below the lab's tested range"})
    if facts["orientation"] != "portrait":
        warnings.append({"code": "orientation", "text": f"the video is {facts['orientation']}; REELMIND's lab clips were mostly 9:16 portrait (no platform claim is made)"})

    # ---- job directory, ids
    registry_path = os.path.join(out_root, "registry.json")
    registry = read_json(registry_path, {"schema": "reelmind.registry.v1", "ids": {}})
    job_id = new_job_id(out_root, args.job_id)
    jdir = os.path.join(out_root, job_id)
    if os.path.exists(jdir):
        raise CompilerError(f"{jdir} already exists; a job never overwrites an earlier one")
    cid = allocate_content_id(job_id, video_sha, registry)
    ids = decoy_ids(job_id, cid, registry)
    os.makedirs(jdir)
    stem = os.path.splitext(os.path.basename(args.video))[0]
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", stem)[:60] or "video"
    out_video = os.path.join(jdir, f"{safe}_marked.mp4")

    prof = {
        "schema": SCHEMA, "job_id": job_id, "content_id": cid, "status": "created", "created_at": now(), "updated_at": now(),
        "encoder": encoder_record(),
        "key": {"fingerprint": key_fingerprint(key), "note": "fingerprint only; the key itself is never stored"},
        "video": {"file": os.path.basename(args.video), "sha256": video_sha, "facts": facts},
        "target_profile": {"file": os.path.basename(args.profile), "sha256": sha256_file(args.profile), "answers": answers, "manual_comments": target_profile.manual_comments(answers),
                           "validation": {"errors": val["errors"], "conflicts": conflicts, "warnings": warnings}, "conflicts_acknowledged": bool(conflicts and args.ack_conflicts)},
        "chip_config": cfg, "decisions": decisions,
        "success_criteria": {
            "required": ["source file unchanged (sha256)", "output decodable with the same size, frame count, duration", "audio stream present when the source has one",
                         "chip blind decode: CRC-16 ok, version 1, content id == job content id", "chip closed-set identification accepts the job id",
                         "clean-room independent decoder recovers the same id", "negative control: the unmarked source is NOT detected (chip and independent)"]
                        + (["audio marker recovered by the chip and by the independent decoder"] if cfg["audio"]["enabled"] else [])
                        + (["pilot (geometry) route reads the delivered file"] if cfg["pilots"]["enabled"] else []),
            "guards": CRITERIA, "level": "local lab, evidence stage H0-H2 only"},
        "marker_link": {"registry": "../registry.json", "key": str(cid), "note": "the payload carries only version + 28-bit content id + CRC; the profile is linked to it through registry.json"},
        "timeline": [{"t": now(), "status": "created"}], "limits": LIMITS,
    }

    def save(status=None, note=None):
        if status:
            prof["status"] = status
            prof["timeline"].append({"t": now(), "status": status, **({"note": note} if note else {})})
        prof["updated_at"] = now()
        write_json(os.path.join(jdir, "profile.json"), prof)
    save()
    registry["ids"][str(cid)] = {"job_id": job_id, "created_at": prof["created_at"], "video_sha256": video_sha, "profile_sha256": prof["target_profile"]["sha256"]}
    write_json(registry_path, registry)

    if args.plan_only:
        save("planned", "--plan-only: nothing embedded")
        prof["timings"] = timings
        return 0, prof

    # ---- embed
    try:
        src_for_chip = args.video
        if cfg["prepare"]:
            t = time.time()
            src_for_chip = os.path.join(jdir, "prepared_source.mp4")
            prepare_source(args.video, src_for_chip, cfg["prepare"])
            timings["prepare_s"] = round(time.time() - t, 2)
            prof["video"]["prepared"] = {"file": "prepared_source.mp4", "sha256": sha256_file(src_for_chip)}
        used = analyse_video(src_for_chip) if cfg["prepare"] else facts
        facts_src = {"frames_used": used["frames"], "duration_used": used["duration"], "audio": used["audio"]}
        save("embedding")
        t = time.time()
        res = cli.embed(src_for_chip, out_video, key, cid, cfg["video"]["strength"], cfg["video"]["floor"], crf=cfg["export"]["crf"], n_pos=cfg["video"]["n_pos"],
                        band=cfg["video"]["band"], audio_db="auto" if cfg["audio"]["enabled"] else None,
                        pilots=cfg["pilots"].get("amplitude", 0.0) if cfg["pilots"]["enabled"] else 0.0, pilot_k=cfg["pilots"].get("k", 12), workers=args.workers)
        timings["embed_s"] = round(time.time() - t, 2)
        prof["embed_result"] = {k: v for k, v in res.items() if k != "out"}
    except (SystemExit, Exception) as e:                                   # the encoder refused or crashed: the job fails, loudly, with the reason
        msg = str(e) if not isinstance(e, SystemExit) else (e.code if isinstance(e.code, str) else f"exit {e.code}")
        prof["failure"] = {"stage": "embed", "reason": str(msg)[:600]}
        save("failed", f"embedding failed: {str(msg)[:200]}")
        _write_reports(jdir, prof, [], {}, timings, time.time() - t_all, args)
        return 1, prof
    if not os.path.isfile(out_video) or os.path.getsize(out_video) == 0:
        prof["failure"] = {"stage": "embed", "reason": "the encoder reported success but no output file exists"}
        save("failed", "no output file")
        _write_reports(jdir, prof, [], {}, timings, time.time() - t_all, args)
        return 1, prof

    # ---- verify
    save("verifying")
    t = time.time()
    checks, det = [], {}
    try:
        checks, det = verify(src_for_chip, out_video, key, cid, cfg, facts_src, ids, cfg["canvas"], timings["embed_s"])
    except Exception as e:
        checks.append({"name": "verification_ran", "ok": False, "required": True, "detail": f"{type(e).__name__}: {str(e)[:300]}"})
    timings["verify_s"] = round(time.time() - t, 2)
    # the source must be byte-identical to what it was before the job
    unchanged = sha256_file(args.video) == video_sha
    checks.insert(0, {"name": "source_file_unchanged", "ok": unchanged, "required": True, "detail": {"sha256": video_sha}})
    ok = all(c["ok"] for c in checks if c["required"])
    timings["total_s"] = round(time.time() - t_all, 2)
    prof["output"] = {"file": os.path.basename(out_video), "sha256": sha256_file(out_video), "size_bytes": os.path.getsize(out_video),
                      "size_ratio_vs_source": round(os.path.getsize(out_video) / max(os.path.getsize(src_for_chip), 1), 3)}
    prof["timings"] = timings
    prof["verification"] = {"checks": checks, "details": det, "passed": ok}
    save("verified" if ok else "failed", None if ok else "verification failed: " + ", ".join(c["name"] for c in checks if c["required"] and not c["ok"]))
    _write_reports(jdir, prof, checks, det, timings, time.time() - t_all, args)
    return (0 if ok else 1), prof


LIMITS = [
    "Local laboratory evidence only (H0-H2): the marker was embedded and read back by local decoders.",
    "Nothing here shows that Instagram/Meta reads, ingests, or ranks on the marker (H3-H5 untested); a local decode is not platform recognition.",
    "The Target Profile is stored as metadata and checked for consistency; it does not change the marker or the payload.",
    "Platform re-encoding is unknown: robustness proxies (if requested) are local ffmpeg re-encodes, not Instagram's pipeline.",
    "Perceptual impact is unmeasured on humans (PSNR/SSIM are sanity guards); the human viewing test remains a separate stage.",
]


def _write_reports(jdir, prof, checks, det, timings, total, args):
    write_json(os.path.join(jdir, "report.json"), {"job_id": prof["job_id"], "content_id": prof["content_id"], "status": prof["status"], "failure": prof.get("failure"),
                                                    "checks": checks, "details": det, "timings": {**timings, "wall_s": round(total, 2)}, "output": prof.get("output"), "limits": LIMITS})
    L = []
    ok = prof["status"] == "verified"
    L.append(f"# REELMIND PROFILE COMPILER — отчёт по заданию {prof['job_id']}")
    L.append("")
    L.append(f"**Результат: {'ПРОВЕРЕНО' if ok else 'НЕ ПРОЙДЕНО'}** — маркер {'обнаружен независимым декодером, id совпадает с заданием' if ok else 'НЕ подтверждён (см. провалившиеся проверки)'}.  ")
    L.append(f"Content ID: `{prof['content_id']}` · статус: `{prof['status']}` · кодер {prof['encoder']['chip_version']} ({(prof['encoder'].get('git_commit') or 'no git')[:10]}, dirty={prof['encoder'].get('git_dirty')})")
    L.append("")
    f = prof["video"]["facts"]
    L.append(f"## Видео\n{f['width']}x{f['height']} ({f['aspect']}, {f['orientation']}), {f['fps']:.2f} fps, {f['duration']:.2f} с, {f['frames']} кадров, {f['codec']}; "
             + (f"аудио {f['audio']['codec']} {f['audio']['sample_rate']} Гц {f['audio'].get('duration') or 0:.1f} с" if f["audio"] else "аудио нет"))
    L.append("")
    L.append("## Выбранная конфигурация чипа")
    for d in prof["decisions"]:
        L.append(f"- **{d['param']}** = `{json.dumps(d['value'], ensure_ascii=False)}` — {d['rule']} ({d['evidence']})")
    L.append("")
    tp = prof["target_profile"]
    if tp["validation"]["conflicts"] or tp["validation"]["warnings"]:
        L.append("## Замечания к Target Profile")
        for c in tp["validation"]["conflicts"]:
            L.append(f"- ПРОТИВОРЕЧИЕ [{c['code']}]: {c['text']} (подтверждено пользователем: {tp['conflicts_acknowledged']})")
        for c in tp["validation"]["warnings"]:
            L.append(f"- предупреждение [{c['code']}]: {c['text']}")
        L.append("")
    if "failure" in prof:
        L.append(f"## Сбой\n{prof['failure']['stage']}: {prof['failure']['reason']}\n")
    if checks:
        L.append("## Проверки результата")
        L.append("| проверка | итог | обязательная | детали |\n|---|---|---|---|")
        for c in checks:
            L.append(f"| {c['name']} | {'OK' if c['ok'] else '**FAIL**'} | {'да' if c['required'] else 'нет'} | `{json.dumps(c['detail'], ensure_ascii=False)[:160]}` |")
        L.append("")
    if prof.get("output"):
        o = prof["output"]
        L.append(f"## Файл\n`{o['file']}` — {o['size_bytes'] / 1e6:.2f} МБ ({o['size_ratio_vs_source']}× от исходника), sha256 `{o['sha256'][:16]}…`\n")
    L.append("## Время")
    L.append(", ".join(f"{k}={v}" for k, v in {**timings, 'wall_s': round(total, 2)}.items()))
    if det:
        L.append(", ".join(f"{k}={v}" for k, v in det.items() if k.startswith("t_")))
    L.append("")
    L.append("## Границы")
    for x in LIMITS:
        L.append(f"- {x}")
    with open(os.path.join(jdir, "report.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


# ---------------------------------------------------------------- CLI
def build_parser():
    ap = argparse.ArgumentParser(prog="reelmind_chip profile", description=__doc__.split("\n\n")[0] + "\n\nAnalyse a video + Target Profile, choose a chip configuration, embed with the EXISTING chip, verify with independent decoders, write profile.json and a report.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--video", required=True, help="input video (never modified)")
    ap.add_argument("--profile", required=True, help="Target Profile JSON (questionnaire answers, schema reelmind.profile.v1)")
    ap.add_argument("--out", required=True, help="output directory (a job folder <JOB>/ and registry.json are created inside; keep it OUTSIDE the git repository)")
    ap.add_argument("--key-file", help="file whose first line is the secret marker key")
    ap.add_argument("--key", help="marker key (visible in process list; prefer --key-file or REELMIND_KEY)")
    ap.add_argument("--job-id", help="fixed job id RM-YYYYMMDD-HHMMSS-xxxx (default: generated)")
    ap.add_argument("--audio", choices=("auto", "off"), default="auto", help="auto: mark the audio too when >= 10.4 s of audio exists (default)")
    ap.add_argument("--pilots", default="off", help="off (default) | auto | amplitude: geometry pilots (opt-in; cost visibility proxy and size)")
    ap.add_argument("--crf", type=int, default=18, help="x264 CRF of the marked file (default 18)")
    ap.add_argument("--strength", type=float, default=cli.DEFAULT["strength"]); ap.add_argument("--floor", type=float, default=cli.DEFAULT["floor"])
    ap.add_argument("--ack-conflicts", action="store_true", help="continue although the checks found contradictions (they are listed in profile.json and the report)")
    ap.add_argument("--no-prepare", action="store_true", help="refuse files whose frame size is not a multiple of 8 instead of cropping them")
    ap.add_argument("--robustness", action="store_true", help="also re-encode the result locally (x264 CRF33, 75%% scale + CRF28) and record whether the id survives (informational)")
    ap.add_argument("--workers", type=int, default=None, help="frame worker threads for the encoder (default: min(4, cpus); results are identical)")
    ap.add_argument("--plan-only", action="store_true", help="analyse, validate and write profile.json (status planned); embed nothing")
    return ap


def main(argv=None):
    a = build_parser().parse_args(argv)
    try:
        code, prof = compile_job(a)
    except CompilerError as e:
        print(f"reelmind_chip profile: refused: {e}", file=sys.stderr)
        return 2
    jdir = os.path.join(os.path.abspath(a.out), prof["job_id"])
    print(json.dumps({"job_id": prof["job_id"], "content_id": prof["content_id"], "status": prof["status"], "dir": jdir,
                      "output": (prof.get("output") or {}).get("file"), "timings": prof.get("timings"),
                      "failed_checks": [c["name"] for c in prof.get("verification", {}).get("checks", []) if c["required"] and not c["ok"]]}, indent=1, ensure_ascii=False))
    return code


if __name__ == "__main__":
    sys.exit(main())
