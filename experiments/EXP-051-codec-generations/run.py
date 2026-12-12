#!/usr/bin/env python3
"""EXP-051 runner: python3 run.py [--workers 3] [--only src,...] [--skip-done] [--out results.jsonl]. Clips: /tmp/exp042 (EXP-042's runner builds them)."""
import argparse, glob, importlib.util, json, os, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, metrics
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.pipeline import decode_closed_set, decode_file
_s = importlib.util.spec_from_file_location("r43", os.path.join(HERE, "..", "EXP-043-pilot-heldout", "run.py")); R43 = importlib.util.module_from_spec(_s); _s.loader.exec_module(R43)
CFG = json.load(open(os.path.join(HERE, "config.json"))); M = CFG["marker"]; C42 = R43.C42
WORK = "/tmp/exp051"; SRC = "/tmp/exp042"


def P(key, canvas):
    return Params(method="ss", strength=M["alpha"], key=key, width=canvas[0], height=canvas[1], n_pos=M["n_pos"], masking=True, temporal="static", fec=True, mask_floor=M["floor"])


def chain(src, dst, steps, tmp):
    cur = src
    for i, st in enumerate(steps):
        out = dst if i == len(steps) - 1 else os.path.join(tmp, f"_g{i}.mp4")
        r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", cur, *st, out], capture_output=True, text=True)
        if r.returncode: raise RuntimeError(r.stderr[-300:])
        cur = out


def job(a):
    src, st = a["src"], a["start"]; canvas = tuple(a["canvas"]); W, H = canvas
    tmp = os.path.join(WORK, f"{src}_{st}"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    marked = os.path.join(tmp, "m.mp4"); bits = payload.pack(a["cid"]); p = P(a["key"], canvas); base = dict(source=src, start=st)
    try:
        lab.mark_clip(a["clip"], marked, lambda y, i: embed_frame(y, bits, p, i), W, H, crf=M["export_crf"])
    except Exception as e:
        return [{**base, "kind": "error", "stage": "mark", "error": str(e)[:300]}]
    ids = [a["cid"]] + [int(x) for x in np.random.default_rng(a["seed"]).choice(1 << 28, size=999, replace=False)]
    dur = 3.0; rows = []
    for tn, steps in CFG["transforms"].items():
        tf = os.path.join(tmp, tn + ".mp4")
        try:
            chain(marked, tf, steps, tmp)
            r = decode_closed_set(tf, p, canvas, ids, 6, 1e-3, 0)
            b = decode_file(tf, [("blind", p, "none")], canvas, true_bits=bits)["blind"]
            rows.append({**base, "kind": "geo", "transform": tn, "closed_hit": bool(r["id"] == ids[0] and r["accepted"]), "exact": bool(b.get("exact", False)), "score": float(r["score"]), "threshold": float(r["threshold"]),
                         "z_abs": b["mean_abs_z"], "kbps": os.path.getsize(tf) * 8 / dur / 1000})
        except Exception as e:
            rows.append({**base, "kind": "geo", "transform": tn, "closed_hit": False, "exact": False, "error": str(e)[:300]})
        if os.path.exists(tf): os.remove(tf)
    for tn in CFG["controls"]["transforms"]:
        tf = os.path.join(tmp, "c_" + tn + ".mp4")
        try:
            chain(a["unmarked"], tf, CFG["transforms"][tn], tmp)
            r = decode_closed_set(tf, p, canvas, ids, 6, 1e-3, 8)
            rows.append({**base, "kind": "control", "transform": tn, "accepted": bool(r["accepted"]), "null_accepts": r.get("null_accepts", 0), "null_tests": r.get("null_tests", 0)})
        except Exception as e:
            rows.append({**base, "kind": "control", "transform": tn, "error": str(e)[:300]})
        if os.path.exists(tf): os.remove(tf)
    shutil.rmtree(tmp, ignore_errors=True); return rows


def completed(here):
    done = set()
    for f in glob.glob(os.path.join(here, "results*.jsonl")):
        for line in open(f):
            if line.strip():
                r = json.loads(line)
                if r.get("kind") == "geo": done.add((r["source"], r["start"]))
    return done


def build_jobs(only=None):
    rng = np.random.default_rng(CFG["seed"]); jobs = []; os.makedirs(WORK, exist_ok=True)
    for src, d in C42["sources"].items():
        canvas = lab.native_canvas(src)
        for st in d["starts"]:
            cid = int(rng.integers(0, 1 << 28)); seed_ids = int(rng.integers(0, 2**31)); key = f"{CFG['key_prefix']}-{src}-{st}"
            if only and src not in only: continue
            jobs.append(dict(src=src, start=st, canvas=canvas, clip=f"{SRC}/clip_{src}_{st}.mp4", unmarked=f"{SRC}/unmarked_{src}_{st}.mp4", cid=cid, key=key, seed=seed_ids))
    return jobs


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=3); ap.add_argument("--only", default=""); ap.add_argument("--skip-done", action="store_true")
    ap.add_argument("--out", default=os.path.join(HERE, "results.jsonl")); ap.add_argument("--mem-gb", type=float, default=6.0); a = ap.parse_args()
    jobs = build_jobs([s for s in a.only.split(",") if s])
    if a.skip_done:
        d = completed(HERE); jobs = [j for j in jobs if (j["src"], j["start"]) not in d]; print(len(jobs), "jobs left", flush=True)
    lab.run_jobs(jobs, job, a.out, a.workers, header=lab.env_header({"exp": "EXP-051", "jobs": len(jobs)}), label="codec", mem_gb=a.mem_gb)
    print("done")


if __name__ == "__main__":
    main()
