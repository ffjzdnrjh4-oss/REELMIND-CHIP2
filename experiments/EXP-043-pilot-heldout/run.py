#!/usr/bin/env python3
"""EXP-043 runner: python3 run.py [--workers 3] [--only src,...] [--skip-done] [--out results.jsonl]. Clips: /tmp/exp042 (built by EXP-042's runner); sources in REELMIND_CORPUS_DIR."""
import argparse, glob, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, perceptual, metrics, geometry as G
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.pipeline import decode_geometric
CFG = json.load(open(os.path.join(HERE, "config.json"))); M = CFG["marker"]
C42 = json.load(open(os.path.join(HERE, "..", "EXP-042-new-source-replication", "config.json")))
WORK = "/tmp/exp043"; SRC = "/tmp/exp042"


def even(x): return int(x) // 2 * 2


def vf_for(name, W, H):
    """verbatim from EXP-033/042 plus the two combined cases of EXP-037"""
    if name == "none": return "null", 26
    if name == "hflip": return "hflip", 26
    if name == "rot180": return "hflip,vflip", 26
    if name == "rot90": return "transpose=1", 26
    if name == "rot_p2": return "rotate=2*PI/180:ow=iw:oh=ih:c=black", 26
    if name == "rot_m5": return "rotate=-5*PI/180:ow=iw:oh=ih:c=black", 26
    if name == "scale0.8_pad":
        w2, h2 = even(W * 0.8), even(H * 0.8); return f"scale={w2}:{h2}:flags=bicubic,pad={W}:{H}:{(W - w2) // 2}:{(H - h2) // 2}:black", 26
    if name == "zoom1.25": return f"crop={even(W / 1.25)}:{even(H / 1.25)},scale={W}:{H}:flags=bicubic", 26
    if name == "crop916":
        if W < 1000: return None, 26
        cw = even(H * 9 / 16); return f"crop={cw}:{H},scale=720:1280:flags=bicubic", 26
    if name == "screen_record":
        w2 = even(1000); h2 = even(1000 * H / W)
        return f"scale={w2}:{h2}:flags=bicubic,pad=1080:1920:40:{(1920 - h2) // 2}:black,drawbox=x=60:y={(1920 - h2) // 2 + 20}:w=120:h=60:color=white@0.85:t=fill,eq=contrast=1.05:brightness=0.02,fps=60", 23
    if name == "rot3_s0.9_crf30": return f"rotate=3*PI/180:ow=iw:oh=ih:c=black,scale={even(W * 0.9)}:{even(H * 0.9)}:flags=bicubic", 30
    if name == "mirror_s0.75_crf33": return f"hflip,scale={even(W * 0.75)}:{even(H * 0.75)}:flags=bicubic", 33
    raise KeyError(name)


def P(key, canvas):
    return Params(method="ss", strength=M["alpha"], key=key, width=canvas[0], height=canvas[1], n_pos=M["n_pos"], masking=True, temporal="static", fec=True, mask_floor=M["floor"])


def job(a):
    src, st, arm = a["src"], a["start"], a["arm"]; canvas = tuple(a["canvas"]); W, H = canvas
    tmp = os.path.join(WORK, f"{src}_{st}_{arm['name']}"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    marked = os.path.join(tmp, "m.mp4"); bits = payload.pack(a["cid"]); p = P(a["key"], canvas); base = dict(source=src, start=st, arm=arm["name"])
    K, amp = arm.get("K", 0), arm.get("amp", 0.0)
    def emb(y, i):
        out = embed_frame(y, bits, p, i)
        if amp > 0: out = np.clip(np.rint(G.embed_pilots(out.astype(np.float32), y, a["key"], amp, K, band=tuple(M["band"]))), 0, 255).astype(np.uint8)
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
    for tn in CFG["transforms"]:
        vf, crf = vf_for(tn, W, H)
        if vf is None: continue
        tf = os.path.join(tmp, tn + ".mp4")
        try:
            lab.ffmpeg_filter(marked, tf, vf, crf=crf)
            r = decode_geometric(tf, p, canvas, ids, K, M["sync_frames"], 6, 1e-3, bits, "pilot", 0, band=tuple(M["band"]))
            r = {"sync": r["sync"], "exact": bool(r.get("exact", False)), "closed_hit": bool(r.get("cs_id") == ids[0] and r.get("cs_accepted", False)), "cs_accepted": bool(r.get("cs_accepted", False)), "z_abs": r.get("mean_abs_z")}
        except Exception as e:
            r = {"sync": None, "exact": False, "closed_hit": False, "error": str(e)[:300]}
        rows.append({**base, "kind": "geo", "transform": tn, **r})
        if os.path.exists(tf): os.remove(tf)
    for tn in ("none", "rot_p2", "hflip", "screen_record"):
        vf, crf = vf_for(tn, W, H); tf = os.path.join(tmp, "c_" + tn + ".mp4")
        try:
            lab.ffmpeg_filter(a["unmarked"], tf, vf, crf=crf)
            r = decode_geometric(tf, p, canvas, ids, K, M["sync_frames"], 6, 1e-3, None, "pilot", 8, band=tuple(M["band"]))
            rows.append({**base, "kind": "control", "transform": tn, "sync": r["sync"], "accepted": bool(r.get("cs_accepted", False)), "null_accepts": r.get("null_accepts", 0), "null_tests": r.get("null_tests", 0)})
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
                if r.get("kind") == "quality": done.add((r["source"], r["start"], r["arm"]))
    return done


def build_jobs(only=None):
    rng = np.random.default_rng(CFG["seed"]); jobs = []; os.makedirs(WORK, exist_ok=True)
    for src, d in C42["sources"].items():
        canvas = lab.native_canvas(src)
        for st in d["starts"]:
            cid = int(rng.integers(0, 1 << 28)); seed_ids = int(rng.integers(0, 2**31)); key = f"{CFG['key_prefix']}-{src}-{st}"
            if only and src not in only: continue
            clip, unmarked = f"{SRC}/clip_{src}_{st}.mp4", f"{SRC}/unmarked_{src}_{st}.mp4"
            for arm in [CFG["reference_arm"]] + CFG["arms"]:
                jobs.append(dict(src=src, start=st, canvas=canvas, clip=clip, unmarked=unmarked, arm=arm, cid=cid, key=key, seed=seed_ids))
    return jobs


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=3); ap.add_argument("--only", default=""); ap.add_argument("--skip-done", action="store_true")
    ap.add_argument("--out", default=os.path.join(HERE, "results.jsonl")); ap.add_argument("--mem-gb", type=float, default=6.0); a = ap.parse_args()
    jobs = build_jobs([s for s in a.only.split(",") if s])
    if a.skip_done:
        d = completed(HERE); jobs = [j for j in jobs if (j["src"], j["start"], j["arm"]["name"]) not in d]; print(len(jobs), "jobs left", flush=True)
    lab.run_jobs(jobs, job, a.out, a.workers, header=lab.env_header({"exp": "EXP-043", "jobs": len(jobs)}), label="pil", mem_gb=a.mem_gb)
    print("done")


if __name__ == "__main__":
    main()
