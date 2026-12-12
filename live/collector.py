#!/usr/bin/env python3
"""REELMIND LIVE collector.

Turns real Claude Code session data into a normalised event stream (data/live-events.jsonl).
Sources (all read-only):
  transcript  ~/.claude/projects/<project>/<session>.jsonl  (+ subagent transcripts if present)
  legacy      .claude/monitor/events.jsonl  (hook logger + fs watcher written earlier; preserved)
  repo        git state + .claude/agents/*.md + .claude/skills/*  (manifest.json)
Nothing is invented: every event comes from a source line. Thinking blocks are never recorded.
Standard library only.
"""
import glob, hashlib, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, ".."))
DATA = os.path.join(HERE, "data")
OUT = os.path.join(DATA, "live-events.jsonl")
LEGACY = os.path.join(REPO, ".claude", "monitor", "events.jsonl")
MAX_TEXT = 4000

_SECRET = re.compile(r"(gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|"
                     r"(?i:(token|secret|password|api[_-]?key|authorization)\s*[=:]\s*\S+))")
_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def _load_extra():
    """Private fragments (e.g. parts of an account name) to mask, one per line, from data/redact.txt (git-ignored)."""
    try:
        with open(os.path.join(DATA, "redact.txt"), encoding="utf-8") as f:
            return [l.strip().lower() for l in f if len(l.strip()) >= 4]
    except OSError:
        return []


_EXTRA = _load_extra()


def redact(s):
    s = _SECRET.sub("[REDACTED]", str(s))
    s = _EMAIL.sub("[email]", s)
    for frag in _EXTRA:
        s = re.sub(re.escape(frag), "[private]", s, flags=re.I)
    return s


def clip(s, n=MAX_TEXT):
    s = redact(s)
    return (s, False) if len(s) <= n else (s[:n] + "\n…[truncated]", True)


_TEST = re.compile(r"\b(pytest|unittest|npm\s+(run\s+)?test|yarn\s+test|go\s+test|cargo\s+test|jest|vitest|playwright\s+test)\b")
_GIT = re.compile(r"(^|[\s;&|(])(git|gh)\s")


def classify(tool, inp):
    if tool == "Bash":
        cmd = (inp or {}).get("command", "")
        if _TEST.search(cmd): return "test"
        if _GIT.search(cmd): return "github"
        return "terminal"
    if tool in ("Read",): return "file-read"
    if tool in ("Write",): return "file-write"
    if tool in ("Edit", "NotebookEdit"): return "file-edit"
    if tool in ("Grep", "Glob"): return "search"
    if tool in ("WebSearch", "WebFetch"): return "research"
    if tool in ("Agent", "Task"): return "agent"
    if tool == "Skill": return "skill"
    if tool.startswith("mcp__"):
        low = tool.lower()
        if any(k in low for k in ("add_repo", "register_repo", "subscribe_pr", "github")): return "github"
        return "mcp"
    return "other"


def title_for(tool, inp):
    inp = inp or {}
    if tool == "Bash": return (inp.get("description") or inp.get("command", "")).strip()[:160]
    if tool in ("Read", "Write", "Edit", "NotebookEdit"): return inp.get("file_path", "")
    if tool in ("Grep", "Glob"): return f'{inp.get("pattern", "")}  {inp.get("path", "")}'.strip()
    if tool in ("Agent", "Task"): return f'{inp.get("subagent_type", "agent")}: {inp.get("description", "")}'
    if tool == "Skill": return inp.get("skill", "")
    if tool in ("WebSearch",): return inp.get("query", "")
    if tool in ("WebFetch",): return inp.get("url", "")
    return tool


class State:
    def __init__(self):
        self.open = {}      # tool_use_id -> event dict (latest revision)
        self.offsets = {}   # path -> byte offset
        self.rev = 0
        self.msgs = set()   # assistant message ids already counted for tokens
        self.texts = set()  # content keys of prompt/message events already emitted (replay guard)
        self.seq = 0

    def next_rev(self):
        self.rev += 1
        return self.rev


def _ts(s):
    """ISO8601 / 'YYYY-MM-DD HH:MM:SSZ' -> epoch ms (int) or None."""
    if not s: return None
    try:
        s = s.strip().replace(" ", "T")
        if s.endswith("Z"): s = s[:-1] + "+00:00"
        from datetime import datetime, timezone
        d = datetime.fromisoformat(s)
        if d.tzinfo is None: d = d.replace(tzinfo=timezone.utc)
        return int(d.timestamp() * 1000)
    except Exception:
        return None


def _mk(st, source, kind, tool, title, ts, **kw):
    st.seq += 1
    ev = {"id": kw.pop("id", f"{source}-{st.seq}"), "seq": st.seq, "rev": st.next_rev(), "ts": ts,
          "source": source, "kind": kind, "tool": tool, "title": redact(title), "status": kw.pop("status", "ok"),
          "agent": kw.pop("agent", "main"), "sidechain": kw.pop("sidechain", False), "detail": kw.pop("detail", {})}
    ev.update(kw)
    return ev


def _text_id(source, kind, ts, text):
    """Content-derived id: stable if the transcript is rewritten/compacted and records are replayed."""
    h = hashlib.sha1(f"{ts}|{kind}|{text}".encode("utf-8", "replace")).hexdigest()[:10]
    return f"{source}-{h}"


def _result_text(content):
    if isinstance(content, str): return content
    if isinstance(content, list):
        return "\n".join(x.get("text", "") for x in content if isinstance(x, dict) and x.get("type") == "text")
    return str(content)


def process_record(rec, st, source):
    """One transcript record -> list of (new or updated) events."""
    out = []
    t = rec.get("type")
    ts = rec.get("timestamp")
    msg = rec.get("message") if isinstance(rec.get("message"), dict) else {}
    content = msg.get("content")
    side = bool(rec.get("isSidechain"))
    if t == "assistant" and isinstance(content, list):
        usage = dict(msg.get("usage") or {})
        mid = msg.get("id")
        if mid is not None:
            if mid in st.msgs: usage["output_tokens"] = None   # same message spans several records
            st.msgs.add(mid)
        for blk in content:
            bt = blk.get("type")
            if bt == "text" and blk.get("text", "").strip():
                txt, trunc = clip(blk["text"])
                eid = _text_id(source, "message", ts, txt)
                if eid in st.texts: continue          # exact replay of an earlier record
                st.texts.add(eid)
                out.append(_mk(st, source, "message", "assistant", txt.split("\n")[0][:160], ts, id=eid,
                               sidechain=side, tokens_out=usage.get("output_tokens"),
                               detail={"text": txt, "truncated": trunc}))
            elif bt == "tool_use":
                inp = blk.get("input") or {}
                tool = blk.get("name", "?")
                safe = {}
                for k, v in inp.items():
                    sv, tr = clip(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, default=str), 3000)
                    safe[k] = sv
                agent = inp.get("subagent_type", "main") if tool in ("Agent", "Task") else "main"
                ev = _mk(st, source, classify(tool, inp), tool, title_for(tool, inp), ts, id=blk.get("id"),
                         status="running", sidechain=side, agent=agent, tokens_out=usage.get("output_tokens"),
                         detail={"input": safe, "t0": _ts(ts)})
                st.open[ev["id"]] = ev
                out.append(ev)
    elif t == "user":
        if isinstance(content, str) or (isinstance(content, list) and content and content[0].get("type") == "text"):
            if rec.get("isMeta") or (rec.get("origin") or {}).get("kind") not in (None, "human"):
                return out
            text = content if isinstance(content, str) else _result_text(content)
            if text.strip() and not text.lstrip().startswith("<"):
                txt, trunc = clip(text)
                eid = _text_id(source, "prompt", ts, txt)
                if eid in st.texts: return out        # exact replay of an earlier record
                st.texts.add(eid)
                out.append(_mk(st, source, "prompt", "user", txt.split("\n")[0][:160], ts, id=eid,
                               detail={"text": txt, "truncated": trunc}))
        elif isinstance(content, list):
            for blk in content:
                if blk.get("type") != "tool_result": continue
                ev = st.open.get(blk.get("tool_use_id"))
                if not ev: continue
                ev = dict(ev)
                tur = rec.get("toolUseResult") if isinstance(rec.get("toolUseResult"), dict) else {}
                text = _result_text(blk.get("content"))
                txt, trunc = clip(text)
                det = dict(ev["detail"])
                det["result"], det["truncated"] = txt, trunc
                if tur.get("stderr"): det["stderr"], _ = clip(tur["stderr"], 1500)
                t1, t0 = _ts(ts), det.get("t0")
                ev.update(status="error" if blk.get("is_error") else "ok", rev=st.next_rev(), detail=det,
                          dur_ms=(t1 - t0) if (t1 is not None and t0 is not None) else None)
                st.open[ev["id"]] = ev
                out.append(ev)
    return out


def _legacy(rec, st):
    kind = rec.get("kind", "other")
    src = "fswatch" if rec.get("event") == "FsWatch" else "hook"
    h = hashlib.sha1(json.dumps(rec, sort_keys=True).encode()).hexdigest()[:10]
    ts = rec.get("ts")
    return _mk(st, src, kind, rec.get("tool", ""), rec.get("detail", ""), ts, id=f"legacy-{h}",
               status="error" if rec.get("error") else "ok", detail={"raw": rec})


def tail_file(path, st, source):
    """Read new complete lines since last offset. Invalid JSON lines are skipped."""
    out = []
    try:
        size = os.path.getsize(path)
    except OSError:
        return out
    off = st.offsets.get(path, 0)
    if size < off: off = 0
    if size == off: return out
    with open(path, "rb") as f:
        f.seek(off)
        chunk = f.read()
    end = chunk.rfind(b"\n")
    if end < 0: return out
    st.offsets[path] = off + end + 1
    for line in chunk[:end].split(b"\n"):
        if not line.strip(): continue
        try:
            rec = json.loads(line)
        except Exception:
            continue
        if source == "legacy":
            out.append(_legacy(rec, st))
        else:
            out.extend(process_record(rec, st, source))
    return out


def transcript_files():
    base = os.path.expanduser("~/.claude/projects")
    files = glob.glob(os.path.join(base, "*", "*.jsonl")) + glob.glob(os.path.join(base, "*", "*", "subagents", "*.jsonl"))
    return sorted(files, key=os.path.getmtime)


def git(*a):
    try:
        return subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return ""


def manifest():
    agents = []
    for p in sorted(glob.glob(os.path.join(REPO, ".claude", "agents", "*.md"))):
        txt = open(p, encoding="utf-8").read()
        m = re.search(r"^description:\s*(.+)$", txt, re.M)
        agents.append({"name": os.path.basename(p)[:-3], "description": (m.group(1).strip() if m else "")[:300]})
    skills = [d for d in sorted(os.listdir(os.path.join(REPO, ".claude", "skills")))
              if os.path.isfile(os.path.join(REPO, ".claude", "skills", d, "SKILL.md"))] \
        if os.path.isdir(os.path.join(REPO, ".claude", "skills")) else []
    tf = transcript_files()
    return {"generated": int(time.time() * 1000), "repo": git("config", "--get", "remote.origin.url"),
            "branch": git("branch", "--show-current"), "head": git("rev-parse", "--short", "HEAD"),
            "dirty_files": len([l for l in git("status", "--short").splitlines() if l.strip()]),
            "agents": agents, "skills": skills, "transcripts": [os.path.basename(f) for f in tf][-3:],
            "sources": {"transcript": bool(tf), "legacy": os.path.exists(LEGACY)}}


def write_events(events):
    if not events: return
    os.makedirs(DATA, exist_ok=True)
    with open(OUT, "a", encoding="utf-8") as f:
        for e in events:
            f.write(json.dumps(e, ensure_ascii=False, default=str) + "\n")


def poll(st):
    ev = []
    for p in transcript_files():
        ev.extend(tail_file(p, st, "transcript"))
    if os.path.exists(LEGACY):
        ev.extend(tail_file(LEGACY, st, "legacy"))
    write_events(ev)
    return ev


def run(interval=0.7, listeners=()):
    st = State()
    os.makedirs(DATA, exist_ok=True)
    open(OUT, "w").close()  # rebuilt from sources on every start; sources stay untouched
    with open(os.path.join(DATA, "collector.pid"), "w") as f: f.write(str(os.getpid()))
    last_m = 0
    while True:
        ev = poll(st)
        for fn in listeners:
            fn(ev)
        if time.time() - last_m > 5:
            with open(os.path.join(DATA, "manifest.json"), "w") as f: json.dump(manifest(), f, ensure_ascii=False)
            last_m = time.time()
        time.sleep(interval)


if __name__ == "__main__":
    run()
