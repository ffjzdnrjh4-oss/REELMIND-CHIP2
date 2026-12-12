#!/usr/bin/env python3
"""EXP-052 runner: python3 run.py [--workers 3] [--skip-done] [--out results.jsonl]. Replicates EXP-035's edits on five other sources; clips are built in /tmp/exp052."""
import argparse, glob, importlib.util, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, video_io, geometry as G
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.pipeline import decode_file, decode_geometric, decode_closed_set
_s = importlib.util.spec_from_file_location("e35", os.path.join(HERE, "..", "EXP-035-edit-operations", "run.py")); E35 = importlib.util.module_from_spec(_s); sys.modules["e35"] = E35; _s.loader.exec_module(E35)
CFG = json.load(open(os.path.join(HERE, "config.json"))); M = CFG["marker"]; WORK = "/tmp/exp052"; os.makedirs(WORK, exist_ok=True)


def P(key, canvas):
    return Params(method="ss", strength=M["alpha"], key=key, width=canvas[0], height=canvas[1], n_pos=M["n_pos"], masking=True, temporal=M["temporal"], fec=M["fec"], mask_floor=M["floor"])


def decode_arm(arm, tf, p, canvas, bits, ids, extra=0):
    if arm["name"] == "base":
        r1 = decode_file(tf, [("k", p, "none")], canvas, bits)["k"]
        cs = decode_closed_set(tf, p, canvas, ids, 6, 1e-3, extra)
        return {"sync": None, "exact": bool(r1["exact"]), "closed_hit": bool(cs["id"] == ids[0] and cs["accepted"]), "z": r1["mean_abs_z"], "closed_acc": bool(cs["accepted"]), "null_accepts": cs.get("null_accepts", 0), "null_tests": cs.get("null_tests", 0)}
    r = decode_geometric(tf, p, canvas, ids, M["K_pilots"], M["sync_frames"], 6, 1e-3, bits, "pilot", extra, band=tuple(M["band"]))
    return {"sync": r["sync"], "exact": bool(r.get("exact", False)), "closed_hit": bool(r.get("cs_id") == ids[0] and r.get("cs_accepted", False)), "z": r.get("mean_abs_z"), "closed_acc": bool(r.get("cs_accepted", False)), "null_accepts": r.get("null_accepts", 0), "null_tests": r.get("null_tests", 0)}


def job(a):
    src, arm = a["src"], a["arm"]; canvas = tuple(a["canvas"]); W, H = canvas
    tmp = os.path.join(WORK, f"{src}_{arm['name']}"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    unmarked, other, marked = a["unmarked"], a["other"], os.path.join(tmp, "m.mp4")
    fps = video_io.probe(unmarked)["fps"]; bits = payload.pack(a["cid"]); p = P(a["key"], canvas); amp = arm["pilot_amp"]
    def emb(y, i):
        out = embed_frame(y, bits, p, i)
        if amp > 0: out = np.clip(np.rint(G.embed_pilots(out.astype(np.float32), y, a["key"], amp, M["K_pilots"], band=tuple(M["band"]))), 0, 255).astype(np.uint8)
        return out
    try:
        lab.mark_clip(unmarked, marked, emb, W, H, crf=M["export_crf"])
    except Exception as e:
        return [{"source": src, "arm": arm["name"], "kind": "error", "stage": "mark", "error": str(e)[:300]}]
    ids = [a["cid"]] + [int(x) for x in np.random.default_rng(a["seed"]).choice(1 << 28, size=999, replace=False)]
    rows = []; base = dict(source=src, arm=arm["name"])
    for tn in CFG["transforms"]:
        tf = os.path.join(tmp, tn + ".mp4")
        try:
            E35.transform(tn, marked, other, tf, W, H, fps); r = decode_arm(arm, tf, p, canvas, bits, ids)
        except Exception as e:
            r = {"sync": None, "exact": False, "closed_hit": False, "error": str(e)[:200]}
        rows.append({**base, "kind": "decode", "transform": tn, "geometric": tn in CFG["geometric_transforms"], **r})
        if os.path.exists(tf): os.remove(tf)
    if arm["name"] == CFG["controls"]["arm"]:
        for tn in CFG["controls"]["unmarked_through"]:
            tf = os.path.join(tmp, "c_" + tn + ".mp4")
            try:
                E35.transform(tn, unmarked, other, tf, W, H, fps); r = decode_arm(arm, tf, p, canvas, None, ids, CFG["controls"]["extra_decoy_keys"])
            except Exception as e:
                r = {"error": str(e)[:200], "closed_acc": False}
            rows.append({**base, "kind": "control", "transform": tn, "sync": r.get("sync"), "accepted": bool(r.get("closed_acc", False)), "null_accepts": r.get("null_accepts", 0), "null_tests": r.get("null_tests", 0), **({"error": r["error"]} if "error" in r else {})})
            if os.path.exists(tf): os.remove(tf)
    shutil.rmtree(tmp, ignore_errors=True); return rows


def build_jobs(only=None):
    rng = np.random.default_rng(CFG["seed"]); jobs = []
    for src, d in CFG["clips"]["sources"].items():
        cid = int(rng.integers(0, 1 << 28)); seed_ids = int(rng.integers(0, 2**31)); key = f"{CFG['key_prefix']}-{src}-{d['start']}"
        if only and src not in only: continue
        un, ot = f"{WORK}/{src}_unmarked.mp4", f"{WORK}/{src}_other.mp4"
        if not os.path.exists(un):
            canvas = lab.make_clip(src, d["start"], CFG["clips"]["seconds"], un)
            lab.make_clip(d["other"], 0.0, 5.2, ot, canvas=canvas, fps=video_io.probe(un)["fps"], crop_to_canvas=False)
        canvas = lab.native_canvas(src)
        for arm in CFG["arms"]:
            jobs.append(dict(src=src, canvas=list(canvas), unmarked=un, other=ot, arm=arm, cid=cid, key=key, seed=seed_ids))
    return jobs


def completed(here):
    done = set()
    for f in glob.glob(os.path.join(here, "results*.jsonl")):
        for line in open(f):
            if line.strip():
                r = json.loads(line)
                if r.get("kind") == "decode" and r["transform"] == list(CFG["transforms"])[-1]: done.add((r["source"], r["arm"]))
    return done


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=3); ap.add_argument("--only", default=""); ap.add_argument("--skip-done", action="store_true")
    ap.add_argument("--out", default=os.path.join(HERE, "results.jsonl")); ap.add_argument("--mem-gb", type=float, default=6.0); a = ap.parse_args()
    jobs = build_jobs([s for s in a.only.split(",") if s])
    if a.skip_done:
        d = completed(HERE); jobs = [j for j in jobs if (j["src"], j["arm"]["name"]) not in d]; print(len(jobs), "jobs left", flush=True)
    lab.run_jobs(jobs, job, a.out, a.workers, header=lab.env_header({"exp": "EXP-052", "jobs": len(jobs)}), label="edits", mem_gb=a.mem_gb)
    print("done")


if __name__ == "__main__":
    main()
