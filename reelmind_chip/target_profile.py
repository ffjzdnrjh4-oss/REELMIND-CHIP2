"""Target Profile (the questionnaire answers that describe who a video is for) - reading, validation and cross-checks.

The Target Profile NEVER enters the 48-bit payload and never changes the marker algorithm: it only decides whether a job may run (errors / unresolved
contradictions), which run parameters the profile compiler selects, and what is written to the per-job metadata. The questionnaire definition lives in
`profile_options.json` (one definition, shared with REELMIND-WORKSPACE). Stdlib only."""
import json
import os
import re

OPTIONS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "profile_options.json")
SCHEMA = "reelmind.profile.v1"

_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class ProfileError(ValueError):
    """The Target Profile file is missing, unreadable or not a JSON object."""


def load_options():
    with open(OPTIONS_FILE, encoding="utf-8") as f:
        return json.load(f)


def clean_text(s, limit):
    return _CTRL.sub("", str(s or "")).strip()[:limit]


def read_profile_file(path):
    """Read a Target Profile JSON file (top level object, or {"profile": {...}}). Returns the RAW dict."""
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        raise ProfileError(f"Target Profile file not found: {path}")
    except (OSError, UnicodeDecodeError) as e:
        raise ProfileError(f"cannot read the Target Profile {path}: {e}")
    except json.JSONDecodeError as e:
        raise ProfileError(f"the Target Profile {path} is not valid JSON: {e}")
    if isinstance(raw, dict) and isinstance(raw.get("profile"), dict):
        raw = raw["profile"]
    if not isinstance(raw, dict):
        raise ProfileError(f"the Target Profile {path} must be a JSON object")
    return raw


def normalize(raw):
    """Keep only known fields; unknown option ids are reported by validate(), never silently dropped."""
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


def manual_comments(p):
    """All free-text answers (these must be READ, not just parsed): {field: text} for the non-empty ones."""
    opts = load_options()
    fields = []
    for q in opts["questions"]:
        if q["type"] == "text":
            fields.append(q["id"])
        else:
            fields += [q[k] for k in ("text", "main") if q.get(k)]
    return {f: p[f] for f in fields if p.get(f, "").strip()}


def validate(p):
    """-> {errors, conflicts, warnings}. errors block the job (missing/invalid answers); conflicts are contradictions that must be reported (and
    acknowledged) before processing; warnings are hints (possible mismatch, thin information)."""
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


# ---------------------------------------------------------------- profile vs the actual video
_NO_AUDIO = re.compile(r"без\s+звук|без\s+музык|беззвуч|no\s+audio|no\s+sound|silent|muted", re.I)
_HAS_AUDIO = re.compile(r"озвуч|голос|музык|закадров|voice[- ]?over|narrat|soundtrack|with\s+music|speech", re.I)
_VERTICAL = re.compile(r"вертикальн|9\s*[:/x]\s*16|portrait|vertical", re.I)
_HORIZONTAL = re.compile(r"горизонтальн|16\s*[:/x]\s*9|landscape|horizontal", re.I)
_SECONDS = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:сек|с\b|sec|seconds|s\b)", re.I)
_MINUTES = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:мин|min)", re.I)


def check_against_video(p, facts):
    """Cross-check the free-text answers against the measured video facts (keyword rules, deliberately conservative: they only fire on an explicit
    statement). A statement in the comments that the measurement contradicts is reported as a CONFLICT; this is a heuristic, a human must read the text."""
    text = " ".join(manual_comments(p).values())
    out = {"conflicts": [], "warnings": []}
    if not text:
        return out

    def add(lst, code, msg):
        out[lst].append({"code": code, "text": msg})

    has_audio = bool(facts.get("audio"))
    if _NO_AUDIO.search(text) and has_audio:
        add("conflicts", "comment_no_audio_but_audio", "Comments say the video has no sound/music, but the file contains an audio stream")
    if _HAS_AUDIO.search(text) and not has_audio and not _NO_AUDIO.search(text):
        add("conflicts", "comment_audio_but_none", "Comments mention voice/music, but the file has no audio stream")
    w, h = facts.get("width", 0), facts.get("height", 0)
    if w and h:
        if _VERTICAL.search(text) and not _HORIZONTAL.search(text) and w > h:
            add("conflicts", "comment_vertical_but_landscape", f"Comments say the video is vertical, but the file is {w}x{h} (landscape)")
        if _HORIZONTAL.search(text) and not _VERTICAL.search(text) and h > w:
            add("conflicts", "comment_horizontal_but_portrait", f"Comments say the video is horizontal, but the file is {w}x{h} (portrait)")
    dur = float(facts.get("duration") or 0)
    if dur:
        claimed = [float(x.replace(",", ".")) for x in _SECONDS.findall(text)] + [60 * float(x.replace(",", ".")) for x in _MINUTES.findall(text)]
        for c in claimed:
            if c >= 3 and abs(c - dur) / dur > 0.35 and len(claimed) == 1:
                add("warnings", "comment_duration_differs", f"Comments mention a duration of {c:g} s but the file lasts {dur:.1f} s")
    return out
