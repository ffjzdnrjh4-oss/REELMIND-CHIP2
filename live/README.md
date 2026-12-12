# REELMIND LIVE

Interactive panel that visualises what Claude Code is really doing. No invented data; simulations are labelled DEMO / SIMULATION.

## Architecture
```
session transcript (~/.claude/projects/*/*.jsonl)  ┐
legacy .claude/monitor/events.jsonl (hooks+fswatch) ├─ collector.py ─ data/live-events.jsonl
git state, .claude/agents, .claude/skills           ┘        │
                                   ┌────────────────────────┼───────────────────────────┐
                       server.py (SSE /stream)      export_sync.py → db_write_files     index.html "Load file"
                       local live panel             published artifact (db onSnapshot)  static events.jsonl
```
## Run locally
`python3 live/server.py --port 8765` then open http://127.0.0.1:8765/ (must be reachable from your browser; in a cloud session use port forwarding or the published artifact).

## Sync to the published artifact
`python3 live/export_sync.py` writes new `data/sync/sNNNN.json` docs; push them with `db_write_files` (path `ev/sNNNN`, plus `meta/manifest`). Not automatic.

## Tests
`cd live && python3 -m pytest -q tests`
