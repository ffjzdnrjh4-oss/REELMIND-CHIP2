#!/usr/bin/env python3
"""REELMIND-WORKSPACE command line. Every command works on files in this folder; the chip itself is only RUN, never edited.

  ws.py chip-lock                 record the chip file hashes at integration time (chip/CHIP.lock.json), once
  ws.py chip-info [--json]        real chip status: commit, version, files, integrity against the lock
  ws.py selfcheck                 can the processor run here? (ffmpeg, ffprobe, chip CLI)
  ws.py ingest JOB.json VIDEO     create/refresh a job from the interface's job document + the downloaded original
  ws.py validate JOB_ID           questionnaire errors / contradictions / warnings
  ws.py probe JOB_ID              facts about the original video
  ws.py analyse JOB_ID ANALYSIS.json   store Claude's analysis (mandatory gate before processing)
  ws.py process JOB_ID            embed with the existing chip, verify, write report (needs status 'ready')
  ws.py state JOB_ID              JSON for the interface (status, validation, analysis, result)
  ws.py export chip               write .local/export/ (workspace_state.json + chipfiles__*.json) for the interface database
  ws.py export job JOB_ID [--asset JSON] [--message TXT]   write .local/export/jobstate__JOB_ID.json (result video asset added after upload)
  ws.py jobs                      list jobs
"""
import argparse, json, os, shutil, subprocess, sys
import wslib as w


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ws.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("chip-lock", "selfcheck", "jobs"):
        sub.add_parser(name)
    sub.choices["chip-lock"].add_argument("--reissue", action="store_true", help="the chip was changed ON PURPOSE (reviewed commit): keep the old lock as chip/CHIP.lock.<old commit>.json and write a new one that records its predecessor")
    c = sub.add_parser("chip-info"); c.add_argument("--json", action="store_true"); c.add_argument("--code", action="store_true", help="include source texts (for the interface)")
    i = sub.add_parser("ingest"); i.add_argument("job_json"); i.add_argument("video", nargs="+", help="the video, or its downloaded parts in order (joined and checked against the uploaded sha256)")
    for name in ("validate", "probe", "process", "state"):
        sub.add_parser(name).add_argument("job_id")
    e = sub.add_parser("export"); e.add_argument("what", choices=("chip", "job")); e.add_argument("job_id", nargs="?"); e.add_argument("--asset"); e.add_argument("--message")
    a_ = sub.add_parser("analyse"); a_.add_argument("job_id"); a_.add_argument("analysis_json")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "chip-lock":
            prev = None
            if os.path.exists(w.CHIP_LOCK):
                if not a.reissue:
                    raise w.WorkspaceError("lock already exists; it is written once, at integration time (use --reissue after a deliberate, reviewed chip change)")
                old = w.read_json(w.CHIP_LOCK)
                archived = os.path.join(os.path.dirname(w.CHIP_LOCK), f"CHIP.lock.{old['commit'][:7]}.json")
                if os.path.exists(archived):
                    raise w.WorkspaceError(f"{archived} already exists")
                os.replace(w.CHIP_LOCK, archived)
                prev = {"commit": old["commit"], "locked": old["locked"], "file": os.path.basename(archived)}
            info = w.chip_info(light=True)
            lock = {"commit": info["commit"], "branch": info["branch"], "locked": w.now(), "files": [{"path": f["path"], "sha256": f["sha256"]} for f in info["files"]]}
            if prev:
                lock["previous"] = prev
            w.write_json(w.CHIP_LOCK, lock)
            print("locked", len(info["files"]), "files at", info["commit"][:7])
        elif a.cmd == "chip-info":
            info = w.chip_info()
            if a.code:
                for f in info["files"]:
                    with open(os.path.join(w.REPO, f["path"]), encoding="utf-8") as fh:
                        f["text"] = fh.read()
            if a.json or a.code:
                print(json.dumps(info, ensure_ascii=False, indent=1))
            else:
                print(f"{info['name']} · commit {info['commit'][:7]} ({info['branch']}) · payload v{info['payload_version']}\n{info['integrity']['summary']}\nentry: {info['entry']}")
                for f in info["files"]:
                    print(f"  {f['path']:34} {f['lines']:5} lines  {f['sha256'][:10]}  {f['doc'][:70]}")
        elif a.cmd == "selfcheck":
            res = {"python": sys.version.split()[0], "ffmpeg": bool(shutil.which("ffmpeg")), "ffprobe": bool(shutil.which("ffprobe"))}
            r = subprocess.run([sys.executable, "-m", "reelmind_chip", "embed", "--help"], cwd=w.REPO, capture_output=True, text=True)
            res["chip_cli"] = r.returncode == 0
            res["chip_integrity"] = w.chip_info(light=True)["integrity"]["summary"]
            res["checked"] = w.now()
            print(json.dumps(res, ensure_ascii=False, indent=1))
            return 0 if res["ffmpeg"] and res["ffprobe"] and res["chip_cli"] else 1
        elif a.cmd == "ingest":
            with open(a.job_json, encoding="utf-8") as f:
                doc = json.loads(f.readline()) if a.job_json.endswith(".txt") else json.load(f)      # db_get dump: one JSON line {"notice","data":{...}}
            doc = doc.get("data", doc)
            video = a.video[0]
            if len(a.video) > 1:
                os.makedirs(os.path.join(w.ROOT, ".local"), exist_ok=True)
                video = os.path.join(w.ROOT, ".local", "_joined.bin")
                with open(video, "wb") as out:
                    for part in a.video:
                        with open(part, "rb") as pf:
                            shutil.copyfileobj(pf, out)
            j = w.ingest(doc, video)
            if len(a.video) > 1:
                os.remove(video)
            print(json.dumps({"id": j["id"], "status": j["status"], "validation": {k: [x["code"] for x in v] for k, v in j["validation"].items()}}, ensure_ascii=False))
        elif a.cmd == "validate":
            print(json.dumps(w.load_job(a.job_id)["validation"], ensure_ascii=False, indent=1))
        elif a.cmd == "probe":
            print(json.dumps(w.load_job(a.job_id)["source"]["facts"], ensure_ascii=False, indent=1))
        elif a.cmd == "analyse":
            with open(a.analysis_json, encoding="utf-8") as f:
                j = w.submit_analysis(a.job_id, json.load(f))
            print("status:", j["status"])
        elif a.cmd == "process":
            res = w.process(a.job_id, progress=lambda m: print(m, flush=True))
            print(json.dumps({k: res.get(k) for k in ("content_id", "output", "verify", "quality")}, ensure_ascii=False, indent=1))
        elif a.cmd == "state":
            j = w.load_job(a.job_id)
            res = w.read_json(os.path.join(w.job_dir(a.job_id), "result.json"), {})
            print(json.dumps({"id": j["id"], "status": j["status"], "updated": j["updated"], "history": j["history"][-12:], "validation": j["validation"], "analysis": j.get("analysis"),
                              "content_id": j.get("content_id"), "result": j.get("result"), "error": res.get("error")}, ensure_ascii=False, indent=1))
        elif a.cmd == "export":
            out = os.path.join(w.ROOT, ".local", "export"); os.makedirs(out, exist_ok=True)
            if a.what == "chip":
                info = w.chip_info(); files = []
                for f in info["files"]:
                    with open(os.path.join(w.REPO, f["path"]), encoding="utf-8") as fh:
                        text = fh.read()
                    w.write_json(os.path.join(out, "chipfiles__" + f["path"].replace("/", "__") + ".json"), {"path": f["path"], "sha256": f["sha256"], "lines": f["lines"], "text": text})
                    files.append({k: f[k] for k in ("path", "lines", "sha256", "doc")})
                sc = json.loads(subprocess.run([sys.executable, __file__, "selfcheck"], capture_output=True, text=True).stdout or "{}")
                chip = {k: info[k] for k in ("name", "commit", "branch", "payload_version", "spec", "integrity", "entry")}; chip["files"] = files
                w.write_json(os.path.join(out, "workspace_state.json"), {"chip": chip, "bridge": {"lastSync": w.now(), "processor": {"ffmpeg": sc.get("ffmpeg"), "chip_cli": sc.get("chip_cli"), "checked": sc.get("checked")}}})
                print("exported", len(files), "chip files ->", out)
            else:
                j = w.load_job(a.job_id)
                res = w.read_json(os.path.join(w.job_dir(a.job_id), "result.json"), {})
                rp = os.path.join(w.DIRS["reports"], a.job_id + ".md")
                doc = {"status": j["status"], "updated": j["updated"], "history": j["history"][-12:], "validation": j["validation"], "analysis": j.get("analysis"), "error": res.get("error")}
                if a.message:
                    doc["message"] = a.message
                if os.path.exists(rp):
                    doc["report"] = open(rp, encoding="utf-8").read()
                if a.asset and j.get("result"):
                    v = j["result"]["verify"]
                    doc["result"] = {"verified": bool(v["video_detected"] and v["closed_set_accepted"]), "content_id": j["content_id"], "unmarked_false_positive": v["unmarked_false_positive"], "asset": json.loads(a.asset)}
                w.write_json(os.path.join(out, "jobstate__" + a.job_id + ".json"), doc)
                print("exported job state ->", out)
        elif a.cmd == "jobs":
            for j in w.list_jobs():
                print(j["id"], j["status"], j["source"]["original_name"])
    except w.WorkspaceError as e:
        print("ERROR:", e, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
