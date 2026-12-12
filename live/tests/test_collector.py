"""Tests for the REELMIND LIVE collector. Fixtures mimic the real Claude Code transcript shape
(verified against a live session transcript) but contain only synthetic text."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import collector as C


def tool_use(tid, name, inp, ts="2026-12-12T02:00:00.000Z", sidechain=False):
    return {"type": "assistant", "timestamp": ts, "isSidechain": sidechain,
            "message": {"content": [{"type": "tool_use", "id": tid, "name": name, "input": inp}],
                        "usage": {"output_tokens": 7}}}


def tool_result(tid, content, is_error=False, ts="2026-12-12T02:00:01.500Z", tur=None):
    r = {"type": "user", "timestamp": ts,
         "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": tid,
                                                    "content": content, "is_error": is_error}]}}
    if tur is not None:
        r["toolUseResult"] = tur
    return r


def test_tool_use_then_result_pairs_into_one_event_with_duration():
    st = C.State()
    ev1 = C.process_record(tool_use("t1", "Bash", {"command": "ls -la"}), st, "transcript")
    assert len(ev1) == 1 and ev1[0]["id"] == "t1" and ev1[0]["status"] == "running"
    assert ev1[0]["kind"] == "terminal" and "ls -la" in ev1[0]["title"]
    ev2 = C.process_record(tool_result("t1", "total 8", tur={"stdout": "total 8", "stderr": ""}), st, "transcript")
    assert len(ev2) == 1 and ev2[0]["id"] == "t1" and ev2[0]["status"] == "ok"
    assert ev2[0]["dur_ms"] == 1500 and ev2[0]["rev"] > ev1[0]["rev"]
    assert ev2[0]["detail"]["result"].startswith("total 8")


def test_error_result_sets_error_status():
    st = C.State()
    C.process_record(tool_use("t2", "Bash", {"command": "false"}), st, "transcript")
    ev = C.process_record(tool_result("t2", "exit 1", is_error=True), st, "transcript")
    assert ev[0]["status"] == "error"


def test_kind_classification():
    assert C.classify("Read", {}) == "file-read"
    assert C.classify("Write", {}) == "file-write"
    assert C.classify("Edit", {}) == "file-edit"
    assert C.classify("Grep", {}) == "search"
    assert C.classify("WebSearch", {}) == "research"
    assert C.classify("Agent", {}) == "agent"
    assert C.classify("Skill", {}) == "skill"
    assert C.classify("Bash", {"command": "python3 -m pytest -q"}) == "test"
    assert C.classify("Bash", {"command": "git push -u origin main"}) == "github"
    assert C.classify("Bash", {"command": "gh api repos/x/y"}) == "github"
    assert C.classify("Bash", {"command": "ls"}) == "terminal"
    assert C.classify("mcp__claude-code-remote__add_repo", {}) == "github"
    assert C.classify("mcp__claude-artifacts__publish_version", {}) == "mcp"


def test_agent_event_carries_subagent_type():
    st = C.State()
    ev = C.process_record(tool_use("a1", "Agent", {"subagent_type": "reelmind-research-analyst",
                                                    "description": "check sources", "prompt": "x"}), st, "transcript")
    assert ev[0]["agent"] == "reelmind-research-analyst" and ev[0]["kind"] == "agent"


def test_sidechain_events_are_attributed_to_subagent_flag():
    st = C.State()
    ev = C.process_record(tool_use("s1", "Read", {"file_path": "/a"}, sidechain=True), st, "transcript")
    assert ev[0]["sidechain"] is True


def test_human_prompt_and_assistant_text():
    st = C.State()
    ev = C.process_record({"type": "user", "timestamp": "2026-12-12T02:00:00.000Z", "origin": {"kind": "human"},
                           "message": {"role": "user", "content": "привет"}}, st, "transcript")
    assert ev[0]["kind"] == "prompt" and ev[0]["title"] == "привет"
    ev = C.process_record({"type": "assistant", "timestamp": "2026-12-12T02:00:02.000Z",
                           "message": {"content": [{"type": "text", "text": "готово"}], "usage": {"output_tokens": 3}}},
                          st, "transcript")
    assert ev[0]["kind"] == "message" and ev[0]["tokens_out"] == 3


def test_thinking_blocks_and_meta_records_are_skipped():
    st = C.State()
    assert C.process_record({"type": "assistant", "timestamp": "t", "message": {"content": [{"type": "thinking", "thinking": ""}]}}, st, "transcript") == []
    assert C.process_record({"type": "system", "subtype": "stop_hook_summary"}, st, "transcript") == []
    assert C.process_record({"type": "attachment", "attachment": {}}, st, "transcript") == []


def test_redaction_of_emails_and_secrets():
    s = C.redact("mail me@example.com token=abc123 ghp_" + "a" * 30)
    assert "me@example.com" not in s and "abc123" not in s and "ghp_" not in s


def test_truncation_marks_event():
    st = C.State()
    C.process_record(tool_use("t3", "Bash", {"command": "echo"}), st, "transcript")
    ev = C.process_record(tool_result("t3", "x" * 20000), st, "transcript")
    assert len(ev[0]["detail"]["result"]) < 6000 and ev[0]["detail"]["truncated"] is True


def test_unmatched_result_is_ignored():
    assert C.process_record(tool_result("nope", "x"), C.State(), "transcript") == []


def test_tail_file_is_incremental_and_ignores_partial_line(tmp_path):
    p = tmp_path / "t.jsonl"
    line1 = json.dumps(tool_use("t9", "Read", {"file_path": "/x"}))
    p.write_text(line1 + "\n" + '{"type": "assi')  # partial second line
    st = C.State()
    out = C.tail_file(str(p), st, "transcript")
    assert [e["id"] for e in out] == ["t9"]
    with open(p, "a") as f:
        f.write('stant"}\n')  # completes garbage line -> invalid json, must not crash
    assert C.tail_file(str(p), st, "transcript") == []


def test_legacy_monitor_lines_are_adopted(tmp_path):
    p = tmp_path / "events.jsonl"
    p.write_text(json.dumps({"ts": "2026-12-12 02:24:26Z", "event": "FsWatch", "tool": "watcher",
                             "kind": "file-write", "detail": "created x"}) + "\n")
    st = C.State()
    out = C.tail_file(str(p), st, "legacy")
    assert out[0]["source"] == "fswatch" and out[0]["kind"] == "file-write" and out[0]["title"] == "created x"


def test_tokens_counted_once_per_message_id():
    st = C.State()
    def rec(blocks):
        return {"type": "assistant", "timestamp": "2026-12-12T02:00:00.000Z",
                "message": {"id": "msg_1", "content": blocks, "usage": {"output_tokens": 100}}}
    a = C.process_record(rec([{"type": "text", "text": "hi"}]), st, "transcript")
    b = C.process_record(rec([{"type": "tool_use", "id": "x1", "name": "Read", "input": {"file_path": "/a"}}]), st, "transcript")
    assert a[0]["tokens_out"] == 100 and b[0]["tokens_out"] is None


def test_text_event_ids_are_content_stable_and_replays_are_skipped():
    """A transcript can contain the same prompt/message again (e.g. after context compaction).
    Ids must not depend on the line position, and an exact replay must not create a second event."""
    rec = {"type": "user", "timestamp": "2026-12-12T02:00:00.000Z", "message": {"role": "user", "content": "hello"}}
    a, b = C.State(), C.State()
    b.seq = 50                                           # different position in a rewritten file
    ea = C.process_record(rec, a, "transcript")
    eb = C.process_record(rec, b, "transcript")
    assert ea[0]["id"] == eb[0]["id"]
    assert C.process_record(rec, a, "transcript") == []   # replay in the same pass is dropped
    arec = {"type": "assistant", "timestamp": "2026-12-12T02:00:05.000Z",
            "message": {"id": "m9", "content": [{"type": "text", "text": "answer"}], "usage": {"output_tokens": 5}}}
    assert C.process_record(arec, a, "transcript")[0]["id"].startswith("transcript-")
    assert C.process_record(arec, a, "transcript") == []


def test_local_extra_redaction_list_masks_private_fragments(monkeypatch):
    monkeypatch.setattr(C, "_EXTRA", ["secretname"])
    assert "secretname" not in C.redact("grep -c 'SecretName' file").lower()
    assert "[private]" in C.redact("x SECRETNAME y")
