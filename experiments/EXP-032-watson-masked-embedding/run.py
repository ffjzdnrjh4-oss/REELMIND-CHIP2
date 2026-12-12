#!/usr/bin/env python3
import json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, perceptual, video_io
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.pipeline import decode_file, decode_closed_set
CFG = json.load(open(os.path.join(HERE, "config.json"))); C29 = json.load(open(os.path.join(ROOT, "experiments", "EXP-029-corpus-replication", "config.json"))); SRCDIR = "/tmp/exp029"; WORK = "/tmp/exp032"
F = CFG["fixed"]
def P(key, cond, canvas):
    return Params(method="ss", strength=float(cond["strength"]), key=key, width=canvas[0], height=canvas[1], n_pos=F["n_pos"], masking=True, temporal=F["temporal"], fec=F["fec"], mask_floor=F["floor_std"], perc=cond["perc"], amp_cap=F["amp_cap"])
def job(a):
    src, st, cond = a["src"], a["start"], a["cond"]; canvas = tuple(a["canvas"]); base = dict(source=src, start=st, cond=cond["name"], perc=cond["perc"], strength=cond["strength"])
    tmp = os.path.join(WORK, f"{src}_{st}_{cond['name']}"); os.makedirs(tmp, exist_ok=True); marked = os.path.join(tmp, "m.mp4")
    bits = payload.pack(a["cid"]); p = P(a["key"], cond, canvas)
    lab.mark_clip(a["clip"], marked, lambda y, i: embed_frame(y, bits, p, i), canvas[0], canvas[1], crf=F["export_crf"])
    v = perceptual.video_visibility(a["unmarked"], marked, step=6, max_frames=12)
    rows = [{**base, "kind": "visibility", **v, "size_ratio": os.path.getsize(marked) / os.path.getsize(a["unmarked"])}]
    ids = [a["cid"]] + [int(x) for x in np.random.default_rng(a["seed"]).choice(1 << 28, size=CFG["decoders"]["closed_set"]["N"] - 1, replace=False)]
    for tn in CFG["transforms"]:
        tf = os.path.join(tmp, tn + ".mp4"); lab.apply_panel(tn, marked, tf)
        specs = [(w, p, w) for w in CFG["decoders"]["blind"]] if cond["perc"] == "watson" else [("none", p, "none")]
        res = decode_file(tf, specs, canvas, bits, keep_z=False)
        cs = decode_closed_set(tf, p, canvas, ids, CFG["decoders"]["closed_set"]["decoy_keys"], CFG["decoders"]["closed_set"]["alpha"], 0, "none")
        rows.append({**base, "kind": "decode", "transform": tn, "blind": {k: {"exact": r["exact"], "mean_abs_z": r["mean_abs_z"]} for k, r in res.items()},
                     "closed_hit": bool(cs["id"] == a["cid"] and cs["accepted"]), "cs_score": cs["score"], "cs_threshold": cs["threshold"]})
        os.remove(tf)
    shutil.rmtree(tmp, ignore_errors=True); return rows
def main():
    rng = np.random.default_rng(CFG["seed"]); jobs = []
    for src, d in C29["sources"].items():
        canvas = lab.native_canvas(src)
        for st in d["starts"]:
            cid = int(rng.integers(0, 1 << 28))
            for cond in CFG["conditions"]:
                jobs.append(dict(src=src, start=st, canvas=canvas, clip=f"{SRCDIR}/clip_{src}_{st}.mp4", unmarked=f"{SRCDIR}/unmarked_{src}_{st}.mp4", cond=cond, cid=cid, key=f"{CFG['key_prefix']}-{src}-{st}", seed=int(rng.integers(0, 2**31))))
    os.makedirs(WORK, exist_ok=True)
    lab.run_jobs(jobs, job, os.path.join(HERE, "results.jsonl"), 4, header=lab.env_header({"exp": "EXP-032", "jobs": len(jobs)}), label="w")
if __name__ == "__main__": main()
