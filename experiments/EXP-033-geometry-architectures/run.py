#!/usr/bin/env python3
import json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, perceptual, video_io, geometry as G
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.pipeline import decode_file, decode_aligned, decode_geometric, decode_closed_set
CFG = json.load(open(os.path.join(HERE, "config.json"))); M = CFG["marker"]; WORK = "/tmp/exp033"; SRC = "/tmp/exp029"
def even(x): return int(x) // 2 * 2
def vf_for(name, W, H):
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
        w2 = even(1000); h2 = even(1000 * H / W); return f"scale={w2}:{h2}:flags=bicubic,pad=1080:1920:40:{(1920 - h2) // 2}:black,drawbox=x=60:y={(1920 - h2) // 2 + 20}:w=120:h=60:color=white@0.85:t=fill,eq=contrast=1.05:brightness=0.02,fps=60", 23
    if name == "scale0.6": return f"scale={even(W * 0.6)}:{even(H * 0.6)}:flags=bicubic", 28
    if name == "rot3_s0.9_crf30": return f"rotate=3*PI/180:ow=iw:oh=ih:c=black,scale={even(W * 0.9)}:{even(H * 0.9)}:flags=bicubic", 30
    if name == "mirror_s0.75_crf33": return f"hflip,scale={even(W * 0.75)}:{even(H * 0.75)}:flags=bicubic", 33
    raise KeyError(name)
def P(key, arm, canvas):
    return Params(method="ss", strength=M["alpha"], key=key, width=canvas[0], height=canvas[1], n_pos=M["n_pos"], masking=True, temporal=M["temporal"], fec=M["fec"], mask_floor=M["floor"], tile=tuple(arm["tile"]) if arm["tile"] else None)
def make_embed(p, arm, bits, key):
    amp = arm["pilot_amp"]
    def emb(y, i):
        out = embed_frame(y, bits, p, i)
        if amp > 0:
            out = np.clip(np.rint(G.embed_pilots(out.astype(np.float32), y, key, amp, M["K_pilots"])), 0, 255).astype(np.uint8)
        return out
    return emb
def decode_arm(arm, tf, p, canvas, bits, ids):
    row = {}
    if arm["name"] == "base":
        r1 = decode_file(tf, [("k", p, "none")], canvas, bits)["k"]
        info = video_io.probe(tf); r2 = {"exact": False}
        if (info["width"], info["height"]) == tuple(canvas):
            try: r2 = decode_aligned(tf, p, None, 3, 3, bits)
            except Exception: pass
        cs = decode_closed_set(tf, p, canvas, ids, 6, 1e-3, 0)
        row.update({"sync": None, "exact": bool(r1["exact"] or r2.get("exact")), "closed_hit": bool(cs["id"] == ids[0] and cs["accepted"]), "z": r1["mean_abs_z"]})
    else:
        r = decode_geometric(tf, p, canvas, ids, M["K_pilots"], 30, 6, 1e-3, bits, "tile" if arm["tile"] else "pilot", 0)
        row.update({"sync": r["sync"], "exact": bool(r.get("exact", False)), "closed_hit": bool(r.get("cs_id") == ids[0] and r.get("cs_accepted", False)), "z": r.get("mean_abs_z"), "A": r.get("A"), "t": r.get("t")})
    return row
def job(a):
    src, st, arm = a["src"], a["start"], a["arm"]; canvas = tuple(a["canvas"]); W, H = canvas
    tmp = os.path.join(WORK, f"{src}_{st}_{arm['name']}"); os.makedirs(tmp, exist_ok=True); marked = os.path.join(tmp, "m.mp4")
    bits = payload.pack(a["cid"]); p = P(a["key"], arm, canvas)
    lab.mark_clip(a["clip"], marked, make_embed(p, arm, bits, a["key"]), W, H, crf=M["export_crf"])
    v = perceptual.video_visibility(a["unmarked"], marked, step=6, max_frames=8)
    base = dict(source=src, start=st, arm=arm["name"])
    rows = [{**base, "kind": "visibility", **v, "size_ratio": os.path.getsize(marked) / os.path.getsize(a["unmarked"])}]
    ids = [a["cid"]] + [int(x) for x in np.random.default_rng(a["seed"]).choice(1 << 28, size=999, replace=False)]
    for tn in CFG["transforms"]:
        vf, crf = vf_for(tn, W, H)
        if vf is None: continue
        tf = os.path.join(tmp, tn + ".mp4")
        try:
            lab.ffmpeg_filter(marked, tf, vf, crf=crf); r = decode_arm(arm, tf, p, canvas, bits, ids)
        except Exception as e:
            r = {"sync": None, "exact": False, "closed_hit": False, "error": str(e)[:200]}
        rows.append({**base, "kind": "decode", "transform": tn, **r})
        if os.path.exists(tf): os.remove(tf)
    if arm["name"] in ("pilot1.0", "tile"):
        for tn in ("none", "rot_p2", "hflip", "screen_record"):
            vf, crf = vf_for(tn, W, H); tf = os.path.join(tmp, "c_" + tn + ".mp4")
            lab.ffmpeg_filter(a["unmarked"], tf, vf, crf=crf)
            r = decode_geometric(tf, p, canvas, ids, M["K_pilots"], 30, 6, 1e-3, None, "tile" if arm["tile"] else "pilot", 8)
            rows.append({**base, "kind": "control", "transform": tn, "sync": r["sync"], "accepted": bool(r.get("cs_accepted", False)), "null_accepts": r.get("null_accepts", 0), "null_tests": r.get("null_tests", 0)})
            os.remove(tf)
    shutil.rmtree(tmp, ignore_errors=True); return rows
def build_jobs():
    rng = np.random.default_rng(CFG["seed"]); jobs = []; os.makedirs(WORK, exist_ok=True)
    for src, st in CFG["clips"]:
        canvas = lab.native_canvas(src); cid = int(rng.integers(0, 1 << 28))
        for arm in CFG["arms"]:
            jobs.append(dict(src=src, start=st, canvas=canvas, clip=f"{SRC}/clip_{src}_{st}.mp4", unmarked=f"{SRC}/unmarked_{src}_{st}.mp4", arm=arm, cid=cid, key=f"{CFG['key_prefix']}-{src}-{st}", seed=int(rng.integers(0, 2**31))))
    return jobs
def main():
    jobs = build_jobs()
    lab.run_jobs(jobs, job, os.path.join(HERE, "results.jsonl"), 4, header=lab.env_header({"exp": "EXP-033", "jobs": len(jobs)}), label="geo")
if __name__ == "__main__": main()
