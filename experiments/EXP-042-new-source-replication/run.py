#!/usr/bin/env python3
"""EXP-042 runner: python3 run.py [--work /tmp/exp042] [--workers 3] [--only src1,src2] [--out results.jsonl].
Corpus sources live outside the repo (REELMIND_CORPUS_DIR, default /tmp/corpus); see config.json for provenance. Local lab only."""
import argparse, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, perceptual, metrics, video_io, geometry as G
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.pipeline import decode_file, decode_aligned, decode_geometric, decode_closed_set
CFG = json.load(open(os.path.join(HERE, "config.json")))
WORK = "/tmp/exp042"


def even(x): return int(x) // 2 * 2


def vf_for(name, W, H):
    """Geometric edits: copied verbatim from EXP-033/run.py so the two experiments are comparable."""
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
    raise KeyError(name)


def P(key, arm, canvas):
    return Params(method="ss", strength=float(arm["alpha"]), key=key, width=canvas[0], height=canvas[1], n_pos=arm["n_pos"], masking=True, temporal="static", fec=True, mask_floor=float(arm["floor"]))


def make_embed(p, arm, bits, key):
    amp = arm.get("pilot_amp", 0.0)
    def emb(y, i):
        out = embed_frame(y, bits, p, i)
        if amp > 0:
            out = np.clip(np.rint(G.embed_pilots(out.astype(np.float32), y, key, amp, arm["K_pilots"])), 0, 255).astype(np.uint8)
        return out
    return emb


def plain_cell(tf, p, pw, canvas, bits, ids, with_wrong_cs):
    r = decode_file(tf, [("k", p, "none"), ("w", pw, "none")], canvas, bits)
    cs = decode_closed_set(tf, p, canvas, ids, 6, 1e-3, 0)
    row = {"exact": bool(r["k"]["exact"]), "closed_hit": bool(cs["id"] == ids[0] and cs["accepted"]), "cs_accepted": bool(cs["accepted"]), "cs_id_ok": bool(cs["id"] == ids[0]),
           "sigma_null": float(cs["sigma_null"]), "z_abs": r["k"]["mean_abs_z"], "wrong_detected": bool(r["w"].get("detected", False))}
    if with_wrong_cs:
        cw = decode_closed_set(tf, pw, canvas, ids, 6, 1e-3, 0)
        row["wrong_cs_accepted"] = bool(cw["accepted"])
    return row


def job(a):
    src, st, arm = a["src"], a["start"], a["arm"]; canvas = tuple(a["canvas"]); W, H = canvas
    tmp = os.path.join(WORK, f"{src}_{st}_{arm['name']}"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    marked = os.path.join(tmp, "m.mp4"); bits = payload.pack(a["cid"]); p = P(a["key"], arm, canvas); pw = P(a["key"] + "-wrong", arm, canvas)
    base = dict(source=src, start=st, arm=arm["name"])
    rows = []
    try:
        lab.mark_clip(a["clip"], marked, make_embed(p, arm, bits, a["key"]), W, H, crf=CFG["export_crf"])
    except Exception as e:
        return [{**base, "kind": "error", "stage": "mark", "error": str(e)[:300]}]
    q = metrics.compare(a["unmarked"], marked); v = perceptual.video_visibility(a["unmarked"], marked, step=6, max_frames=8)
    rows.append({**base, "kind": "quality", "psnr_y": q["psnr_y"], "ssim_y": q["ssim_y"], "size_ratio": os.path.getsize(marked) / os.path.getsize(a["unmarked"]), **{f"vis_{k}": val for k, val in v.items() if isinstance(val, (int, float))}})
    ids = [a["cid"]] + [int(x) for x in np.random.default_rng(a["seed"]).choice(1 << 28, size=999, replace=False)]
    if arm["name"] in ("a8", "a6"):
        for tn in CFG["plain_transforms"]:
            tf = os.path.join(tmp, tn + ".mp4")
            try:
                lab.apply_panel(tn, marked, tf); r = plain_cell(tf, p, pw, canvas, bits, ids, arm["name"] == "a8")
            except Exception as e:
                r = {"exact": False, "closed_hit": False, "error": str(e)[:300]}
            rows.append({**base, "kind": "plain", "transform": tn, **r})
            if os.path.exists(tf): os.remove(tf)
        if arm["name"] == "a8":                                   # base arm on the geometric core set (no sync) + unmarked controls
            for tn in CFG["geo_transforms_core"]:
                vf, crf = vf_for(tn, W, H)
                if vf is None: continue
                tf = os.path.join(tmp, "g_" + tn + ".mp4")
                try:
                    lab.ffmpeg_filter(marked, tf, vf, crf=crf)
                    r1 = decode_file(tf, [("k", p, "none")], canvas, bits)["k"]; r2 = {"exact": False}
                    if tuple((video_io.probe(tf)[k] for k in ("width", "height"))) == tuple(canvas):
                        try: r2 = decode_aligned(tf, p, None, 3, 3, bits)
                        except Exception: pass
                    cs = decode_closed_set(tf, p, canvas, ids, 6, 1e-3, 0)
                    r = {"exact": bool(r1["exact"] or r2.get("exact")), "closed_hit": bool(cs["id"] == ids[0] and cs["accepted"]), "cs_accepted": bool(cs["accepted"]), "sync": None}
                except Exception as e:
                    r = {"exact": False, "closed_hit": False, "error": str(e)[:300]}
                rows.append({**base, "kind": "geo", "arm_geo": "base", "transform": tn, **r})
                if os.path.exists(tf): os.remove(tf)
            for tn in ("crf28", "crf36"):                        # unmarked controls through the plain panel
                tf = os.path.join(tmp, "c_" + tn + ".mp4")
                try:
                    lab.apply_panel(tn, a["unmarked"], tf)
                    cs = decode_closed_set(tf, p, canvas, ids, 6, 1e-3, 0); csw = decode_closed_set(tf, pw, canvas, ids, 6, 1e-3, 0)
                    rows.append({**base, "kind": "control", "transform": tn, "accepted": bool(cs["accepted"]), "wrong_accepted": bool(csw["accepted"])})
                except Exception as e:
                    rows.append({**base, "kind": "control", "transform": tn, "error": str(e)[:300]})
                if os.path.exists(tf): os.remove(tf)
    else:                                                          # pilot arm
        for tn in CFG["geo_transforms_core"]:
            vf, crf = vf_for(tn, W, H)
            if vf is None: continue
            tf = os.path.join(tmp, "g_" + tn + ".mp4")
            try:
                lab.ffmpeg_filter(marked, tf, vf, crf=crf)
                r = decode_geometric(tf, p, canvas, ids, arm["K_pilots"], 30, 6, 1e-3, bits, "pilot", 0)
                r = {"sync": r["sync"], "exact": bool(r.get("exact", False)), "closed_hit": bool(r.get("cs_id") == ids[0] and r.get("cs_accepted", False)), "cs_accepted": bool(r.get("cs_accepted", False)), "z_abs": r.get("mean_abs_z")}
            except Exception as e:
                r = {"sync": None, "exact": False, "closed_hit": False, "error": str(e)[:300]}
            rows.append({**base, "kind": "geo", "arm_geo": "pilot1.5", "transform": tn, **r})
            if os.path.exists(tf): os.remove(tf)
        for tn in ("none", "rot_p2", "hflip", "screen_record"):    # unmarked controls with extra decoy keys, as in EXP-033
            vf, crf = vf_for(tn, W, H); tf = os.path.join(tmp, "c_" + tn + ".mp4")
            try:
                lab.ffmpeg_filter(a["unmarked"], tf, vf, crf=crf)
                r = decode_geometric(tf, p, canvas, ids, arm["K_pilots"], 30, 6, 1e-3, None, "pilot", 8)
                rows.append({**base, "kind": "control", "transform": tn, "sync": r["sync"], "accepted": bool(r.get("cs_accepted", False)), "null_accepts": r.get("null_accepts", 0), "null_tests": r.get("null_tests", 0)})
            except Exception as e:
                rows.append({**base, "kind": "control", "transform": tn, "error": str(e)[:300]})
            if os.path.exists(tf): os.remove(tf)
    shutil.rmtree(tmp, ignore_errors=True); return rows


def build_jobs(only=None):
    rng = np.random.default_rng(CFG["seed"]); jobs = []; os.makedirs(WORK, exist_ok=True)
    for src, d in CFG["sources"].items():
        canvas = lab.native_canvas(src)
        for st in d["starts"]:
            cid = int(rng.integers(0, 1 << 28)); seed_ids = int(rng.integers(0, 2**31)); key = f"{CFG['key_prefix']}-{src}-{st}"
            if only and src not in only: continue
            clip = os.path.join(WORK, f"clip_{src}_{st}.mp4"); unmarked = os.path.join(WORK, f"unmarked_{src}_{st}.mp4")
            if not os.path.exists(unmarked):
                lab.make_clip(src, st, CFG["clip_s"], clip, canvas)
                video_io.write_video(video_io.read_frames(clip), unmarked, canvas[0], canvas[1], video_io.probe(clip)["fps"], crf=CFG["export_crf"])
            for arm in CFG["plain_arms"] + [CFG["geo_arm"]]:
                jobs.append(dict(src=src, start=st, canvas=canvas, clip=clip, unmarked=unmarked, arm=arm, cid=cid, key=key, seed=seed_ids))
    return jobs


def completed_jobs():
    """(source, start, arm) of jobs whose rows are already in a results*.jsonl next to this file (a job returns all its rows at once; its quality row marks it complete).
    Used to resume after the worker process was killed (EXP-042 lost 16 of 48 jobs to a session restart)."""
    import glob
    done = set()
    for f in glob.glob(os.path.join(HERE, "results*.jsonl")):
        for line in open(f):
            if line.strip():
                r = json.loads(line)
                if r.get("kind") == "quality": done.add((r["source"], r["start"], r["arm"]))
    return done


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--skip-done", action="store_true", help="skip jobs already present in results*.jsonl (resume)"); ap.add_argument("--workers", type=int, default=3); ap.add_argument("--only", default=""); ap.add_argument("--out", default=os.path.join(HERE, "results.jsonl")); ap.add_argument("--mem-gb", type=float, default=6.0); a = ap.parse_args()
    only = [s for s in a.only.split(",") if s]; jobs = build_jobs(only)
    if a.skip_done:
        done = completed_jobs(); jobs = [j for j in jobs if (j["src"], j["start"], j["arm"]["name"]) not in done]; print(len(jobs), "jobs left after skipping completed ones", flush=True)
    lab.run_jobs(jobs, job, a.out, a.workers, header=lab.env_header({"exp": "EXP-042", "jobs": len(jobs)}), label="rep", mem_gb=a.mem_gb)
    print("done")


if __name__ == "__main__":
    main()
