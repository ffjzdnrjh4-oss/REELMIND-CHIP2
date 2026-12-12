#!/usr/bin/env python3
import importlib.util, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, perceptual, video_io, geometry as G
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.pipeline import decode_geometric
_s = importlib.util.spec_from_file_location("e33run", os.path.join(ROOT, "experiments", "EXP-033-geometry-architectures", "run.py")); E33 = importlib.util.module_from_spec(_s); _s.loader.exec_module(E33)
CFG = json.load(open(os.path.join(HERE, "config.json"))); M = CFG["marker"]; WORK = "/tmp/exp037"; SRC = "/tmp/exp029"
def P(key, canvas): return Params(method="ss", strength=M["alpha"], key=key, width=canvas[0], height=canvas[1], n_pos=M["n_pos"], masking=True, temporal=M["temporal"], fec=M["fec"], mask_floor=M["floor"])
def make_embed(p, arm, bits, key):
    def emb(y, i):
        out = embed_frame(y, bits, p, i)
        if arm["amp"] > 0: out = np.clip(np.rint(G.embed_pilots(out.astype(np.float32), y, key, arm["amp"], arm["K"], band=tuple(arm["band"]))), 0, 255).astype(np.uint8)
        return out
    return emb
def dec(arm, tf, p, canvas, bits, ids, extra=0):
    r = decode_geometric(tf, p, canvas, ids, arm["K"], arm["sync_frames"], 6, 1e-3, bits, "pilot", extra, band=tuple(arm["band"]))
    return {"sync": r["sync"], "exact": bool(r.get("exact", False)), "closed_hit": bool(r.get("cs_id") == ids[0] and r.get("cs_accepted", False)), "z": r.get("mean_abs_z"), "closed_acc": bool(r.get("cs_accepted", False)), "null_accepts": r.get("null_accepts", 0), "null_tests": r.get("null_tests", 0)}
def job(a):
    src, st, arm = a["src"], a["start"], a["arm"]; canvas = tuple(a["canvas"]); W, H = canvas
    tmp = os.path.join(WORK, f"{src}_{st}_{arm['name']}"); os.makedirs(tmp, exist_ok=True); marked = os.path.join(tmp, "m.mp4")
    bits = payload.pack(a["cid"]); p = P(a["key"], canvas)
    lab.mark_clip(a["clip"], marked, make_embed(p, arm, bits, a["key"]), W, H, crf=M["export_crf"])
    v = perceptual.video_visibility(a["unmarked"], marked, step=6, max_frames=8)
    base = dict(source=src, start=st, arm=arm["name"])
    rows = [{**base, "kind": "visibility", **v, "size_ratio": os.path.getsize(marked) / os.path.getsize(a["unmarked"])}]
    if arm["name"] == "base": shutil.rmtree(tmp, ignore_errors=True); return rows
    ids = [a["cid"]] + [int(x) for x in np.random.default_rng(a["seed"]).choice(1 << 28, size=999, replace=False)]
    for tn in CFG["transforms"]:
        vf, crf = E33.vf_for(tn, W, H)
        if vf is None: continue
        tf = os.path.join(tmp, tn + ".mp4")
        try: lab.ffmpeg_filter(marked, tf, vf, crf=crf); r = dec(arm, tf, p, canvas, bits, ids)
        except Exception as e: r = {"sync": None, "exact": False, "closed_hit": False, "error": str(e)[:200]}
        rows.append({**base, "kind": "decode", "transform": tn, **r})
        if os.path.exists(tf): os.remove(tf)
    if arm["name"] == CFG["controls"]["arm"]:
        for tn in CFG["controls"]["transforms"]:
            vf, crf = E33.vf_for(tn, W, H); tf = os.path.join(tmp, "c_" + tn + ".mp4")
            try: lab.ffmpeg_filter(a["unmarked"], tf, vf, crf=crf); r = dec(arm, tf, p, canvas, None, ids, CFG["controls"]["extra_decoy_keys"])
            except Exception as e: r = {"sync": None, "closed_acc": False, "error": str(e)[:200]}
            rows.append({**base, "kind": "control", "transform": tn, "sync": r.get("sync"), "accepted": bool(r.get("closed_acc", False)), "null_accepts": r.get("null_accepts", 0), "null_tests": r.get("null_tests", 0)})
            if os.path.exists(tf): os.remove(tf)
    shutil.rmtree(tmp, ignore_errors=True); return rows
def build_jobs():
    rng = np.random.default_rng(CFG["seed"]); jobs = []; os.makedirs(WORK, exist_ok=True)
    for src, st in CFG["clips"]:
        canvas = lab.native_canvas(src); cid = int(rng.integers(0, 1 << 28))
        for arm in CFG["arms"]:
            jobs.append(dict(src=src, start=st, canvas=canvas, clip=f"{SRC}/clip_{src}_{st}.mp4", unmarked=f"{SRC}/unmarked_{src}_{st}.mp4", arm=arm, cid=cid, key=f"{CFG['key_prefix']}-{src}-{st}", seed=int(rng.integers(0, 2**31))))
    return jobs
if __name__ == "__main__":
    jobs = build_jobs()
    lab.run_jobs(jobs, job, os.path.join(HERE, "results.jsonl"), int(os.environ.get("W", "4")), header=lab.env_header({"exp": "EXP-037", "jobs": len(jobs)}), label="pcost", mem_gb=5)
