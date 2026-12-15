#!/usr/bin/env python3
"""Export not-yet-synced events as size-bounded JSON documents for the published artifact's database.
    python3 live/export_sync.py          -> writes data/sync/s<N>.json (+ data/sync/meta.json); prints the file list
Each document is a NEW db path ev/s<N> (no ifVersion needed). The page merges events by id (latest rev wins).
"""
import json, os, sys
import collector as C

SYNC = os.path.join(C.DATA, "sync")
STATE = os.path.join(SYNC, "state.json")
LIMIT = 180_000  # bytes per document (db cap is 256 KiB)


def main():
    os.makedirs(SYNC, exist_ok=True)
    st = C.State()
    rows = []  # read sources directly (does not touch the server's live-events.jsonl)
    for p in C.transcript_files():
        rows.extend(C.tail_file(p, st, "transcript"))
    if os.path.exists(C.LEGACY):
        rows.extend(C.tail_file(C.LEGACY, st, "legacy"))
    sent = json.load(open(STATE)) if os.path.exists(STATE) else {"rev": 0, "n": 0}
    # latest revision per id that is newer than what was already exported
    latest = {}
    for r in rows:
        latest[r["id"]] = r
    key = lambda r: (r["seq"], r["rev"])
    todo = [r for r in sorted(latest.values(), key=key) if f'{r["id"]}:{r["status"]}:{r.get("dur_ms")}' not in sent.get("seen", [])]
    docs, cur, size = [], [], 0
    for r in todo:
        b = len(json.dumps(r, ensure_ascii=False))
        if cur and size + b > LIMIT:
            docs.append(cur); cur, size = [], 0
        cur.append(r); size += b
    if cur: docs.append(cur)
    files = []
    for d in docs:
        sent["n"] += 1
        p = os.path.join(SYNC, f"s{sent['n']:04d}.json")
        json.dump({"events": d, "exported": C.manifest()["generated"]}, open(p, "w", encoding="utf-8"), ensure_ascii=False)
        files.append((f"ev/s{sent['n']:04d}", p))
    sent["seen"] = sorted(set(sent.get("seen", [])) | {f'{r["id"]}:{r["status"]}:{r.get("dur_ms")}' for r in todo})
    json.dump(sent, open(STATE, "w"))
    mp = os.path.join(SYNC, "meta.json")
    json.dump(C.manifest(), open(mp, "w", encoding="utf-8"), ensure_ascii=False)
    print(json.dumps({"new_docs": files, "meta": mp, "events_exported": len(todo)}, indent=1))


if __name__ == "__main__":
    main()
