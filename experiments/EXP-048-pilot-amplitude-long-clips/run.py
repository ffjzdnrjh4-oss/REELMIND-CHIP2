#!/usr/bin/env python3
"""EXP-048 runner: python3 run.py [--workers 3] [--only src,...] [--out results.jsonl]. Builds its own 8-s clips in /tmp/exp048 from the corpus (REELMIND_CORPUS_DIR); not in the repo.
Every transformed file is decoded with sync_frames 60 and 200 (paired rows) by the current pilot estimator."""
import argparse, importlib.util, json, os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, perceptual, metrics, video_io, geometry as G
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.pipeline import decode_geometric
_s = importlib.util.spec_from_file_location("r43", os.path.join(HERE, "..", "EXP-043-pilot-heldout", "run.py")); R43 = importlib.util.module_from_spec(_s); _s.loader.exec_module(R43)
CFG = json.load(open(os.path.join(HERE, "config.json"))); M = CFG["marker"]; WORK = "/tmp/exp048"; vf_for = R43.vf_for


def P(key, canvas):
    return Params(method="ss", strength=M["alpha"], key=key, width=canvas[0], height=canvas[1], n_pos=M["n_pos"], masking=True, temporal="static", fec=True, mask_floor=M["floor"])


def dec(tf, p, canvas, ids, K, bits, sync_frames, extra_null=0, true_bits=True):
    t0 = time.time()
    r = decode_geometric(tf, p, canvas, ids, K, sync_frames, 6, 1e-3, bits if true_bits else None, "pilot", extra_null, band=tuple(M["band"]))
    return r, time.time() - t0


def job(a):
    src, st, arm = a["src"], a["start"], a["arm"]; canvas = tuple(a["canvas"]); W, H = canvas
    tmp = os.path.join(WORK, f"{src}_{arm['name']}"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    marked = os.path.join(tmp, "m.mp4"); bits = payload.pack(a["cid"]); p = P(a["key"], canvas); base = dict(source=src, start=st, arm=arm["name"])
    K, amp = arm.get("K", 0), arm.get("amp", 0.0)
    def emb(y, i):
        out = embed_frame(y, bits, p, i)
        if amp > 0:
            out = np.clip(np.rint(G.embed_pilots(out.astype(np.float32), y, a["key"], amp, K, band=tuple(M["band"]))), 0, 255).astype(np.uint8)
        return out
    try:
        lab.mark_clip(a["clip"], marked, emb, W, H, crf=M["export_crf"])
    except Exception as e:
        return [{**base, "kind": "error", "stage": "mark", "error": str(e)[:300]}]
    q = metrics.compare(a["unmarked"], marked); v = perceptual.video_visibility(a["unmarked"], marked, step=6, max_frames=8)
    rows = [{**base, "kind": "quality", "psnr_y": q["psnr_y"], "ssim_y": q["ssim_y"], "size_ratio": os.path.getsize(marked) / os.path.getsize(a["unmarked"]), **{f"vis_{k}": val for k, val in v.items() if isinstance(val, (int, float))}}]
    if arm["name"] == "base":
        shutil.rmtree(tmp, ignore_errors=True); return rows
    ids = [a["cid"]] + [int(x) for x in np.random.default_rng(a["seed"]).choice(1 << 28, size=999, replace=False)]
    for tn in CFG["transforms_core"] + CFG["transforms_hard"]:
        vf, crf = vf_for(tn, W, H); tf = os.path.join(tmp, tn + ".mp4")
        try:
            lab.ffmpeg_filter(marked, tf, vf, crf=crf)
            for sf in CFG["sync_frames"]:
                r, dt = dec(tf, p, canvas, ids, K, bits, sf)
                rows.append({**base, "kind": "geo", "transform": tn, "hard": tn in CFG["transforms_hard"], "sync_frames": sf, "sync": r["sync"], "exact": bool(r.get("exact", False)),
                             "closed_hit": bool(r.get("cs_id") == ids[0] and r.get("cs_accepted", False)), "cs_accepted": bool(r.get("cs_accepted", False)), "z_abs": r.get("mean_abs_z"), "t_s": dt, "n_cands": r.get("n_cands")})
        except Exception as e:
            rows.append({**base, "kind": "geo", "transform": tn, "hard": tn in CFG["transforms_hard"], "sync_frames": None, "sync": None, "exact": False, "closed_hit": False, "error": str(e)[:300]})
        if os.path.exists(tf): os.remove(tf)
    for tn in ("none", "rot_p2", "hflip", "screen_record"):
        vf, crf = vf_for(tn, W, H); tf = os.path.join(tmp, "c_" + tn + ".mp4")
        try:
            lab.ffmpeg_filter(a["unmarked"], tf, vf, crf=crf)
            r, _ = dec(tf, p, canvas, ids, K, None, max(CFG["sync_frames"]), 8, False)
            rows.append({**base, "kind": "control", "transform": tn, "sync": r["sync"], "accepted": bool(r.get("cs_accepted", False)), "null_accepts": r.get("null_accepts", 0), "null_tests": r.get("null_tests", 0)})
        except Exception as e:
            rows.append({**base, "kind": "control", "transform": tn, "error": str(e)[:300]})
        if os.path.exists(tf): os.remove(tf)
    shutil.rmtree(tmp, ignore_errors=True); return rows


def build_jobs(only=None):
    rng = np.random.default_rng(CFG["seed"]); jobs = []; os.makedirs(WORK, exist_ok=True)
    for src, d in CFG["clips"]["sources"].items():
        canvas = lab.native_canvas(src); st = d["start"]
        cid = int(rng.integers(0, 1 << 28)); seed_ids = int(rng.integers(0, 2**31)); key = f"{CFG['key_prefix']}-{src}-{st}"
        if only and src not in only:
            continue
        clip, unmarked = f"{WORK}/clip_{src}_{st}.mp4", f"{WORK}/unmarked_{src}_{st}.mp4"
        if not os.path.exists(unmarked):
            lab.make_clip(src, st, CFG["clips"]["seconds"], clip, canvas)
            video_io.write_video(video_io.read_frames(clip), unmarked, canvas[0], canvas[1], video_io.probe(clip)["fps"], crf=CFG["clips"]["export_crf"])
        for arm in [CFG["reference_arm"]] + CFG["arms"]:
            jobs.append(dict(src=src, start=st, canvas=canvas, clip=clip, unmarked=unmarked, arm=arm, cid=cid, key=key, seed=seed_ids))
    return jobs


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=3); ap.add_argument("--only", default=""); ap.add_argument("--out", default=os.path.join(HERE, "results.jsonl")); ap.add_argument("--mem-gb", type=float, default=6.0); a = ap.parse_args()
    jobs = build_jobs([s for s in a.only.split(",") if s])
    lab.run_jobs(jobs, job, a.out, a.workers, header=lab.env_header({"exp": "EXP-048", "jobs": len(jobs)}), label="long", mem_gb=a.mem_gb)
    print("done")


if __name__ == "__main__":
    main()
