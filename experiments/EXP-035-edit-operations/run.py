#!/usr/bin/env python3
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, perceptual, video_io, geometry as G
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.pipeline import decode_file, decode_geometric, decode_closed_set
CFG = json.load(open(os.path.join(HERE, "config.json"))); M = CFG["marker"]; WORK = "/tmp/exp035"; FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
os.makedirs(WORK, exist_ok=True)

def x264(crf): return ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", "-an"]
def run_ff(inputs, fc=None, vf=None, out=None, crf=26):
    cmd = lab.FF[:]
    for i in inputs: cmd += ["-i", i]
    cmd += (["-filter_complex", fc, "-map", "[v]"] if fc else (["-vf", vf] if vf else [])) + x264(crf) + [out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: raise RuntimeError("ffmpeg failed: " + r.stderr[-300:])

def transform(name, marked, other, out, W, H, fps):
    F = f"{fps:g}"
    simple = {
        "caption": f"drawbox=x=0:y=ih*0.78:w=iw:h=ih*0.22:color=black@0.55:t=fill,drawtext=fontfile={FONT}:text='REELMIND TEST CAPTION':fontcolor=white:fontsize=h/12:x=(w-text_w)/2:y=h*0.84,drawbox=x=iw*0.05:y=ih*0.06:w=iw*0.14:h=ih*0.14:color=yellow@0.9:t=fill",
        "grade": "eq=contrast=1.25:saturation=1.4:gamma=0.85,vignette=PI/5",
        "blur": "gblur=sigma=1.2", "sharpen": "unsharp=5:5:1.5", "denoise": "hqdn3d=4:3:6:6", "grain": "noise=alls=8:allf=t+u",
        "speed125": f"setpts=PTS/1.25,fps={F}", "slow05": f"setpts=PTS*2,fps={F}",
        "cut_mid": "select='lt(t,1.5)+gt(t,3.0)',setpts=N/FRAME_RATE/TB",
        "crop_zoom105": f"crop=trunc(iw/1.05/2)*2:trunc(ih/1.05/2)*2,scale={W}:{H}:flags=bicubic",
        "kenburns": f"zoompan=z='min(1+0.0015*on,1.2)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={F}",
    }
    if name in simple: return run_ff([marked], vf=simple[name], out=out)
    if name == "intro_outro":
        fc = f"[1:v]fps={F},scale={W}:{H},setsar=1,split=2[o1][o2];[o1]trim=0:3,setpts=PTS-STARTPTS[a];[o2]trim=0:3,setpts=PTS-STARTPTS[c];[0:v]fps={F},setsar=1,setpts=PTS-STARTPTS[m];[a][m][c]concat=n=3:v=1:a=0[v]"
        return run_ff([marked, other], fc=fc, out=out)
    if name == "mid_insert":
        fc = f"[0:v]fps={F},setsar=1,split=2[m1][m2];[m1]trim=0:2,setpts=PTS-STARTPTS[a];[m2]trim=2:5,setpts=PTS-STARTPTS[c];[1:v]fps={F},scale={W}:{H},setsar=1,trim=0:2,setpts=PTS-STARTPTS[o];[a][o][c]concat=n=3:v=1:a=0[v]"
        return run_ff([marked, other], fc=fc, out=out)
    if name == "bg_blur_916":
        fc = "[0:v]split[a][b];[b]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=25:2[bg];[a]scale=1080:-2[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2[v]"
        return run_ff([marked], fc=fc, out=out)
    if name == "pip_75":
        fc = "[1:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1[bg];[0:v]scale=810:-2,setsar=1[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2:shortest=1[v]"
        return run_ff([marked, other], fc=fc, out=out)
    if name == "double_gen":
        tmp = out + ".g1.mp4"; run_ff([marked], vf=None, out=tmp, crf=28)
        run_ff([tmp], vf=f"scale=trunc(iw*0.9/2)*2:trunc(ih*0.9/2)*2:flags=bicubic", out=out, crf=32); os.remove(tmp); return
    raise KeyError(name)

def P(key, canvas): return Params(method="ss", strength=M["alpha"], key=key, width=canvas[0], height=canvas[1], n_pos=M["n_pos"], masking=True, temporal=M["temporal"], fec=M["fec"], mask_floor=M["floor"])
def make_embed(p, amp, bits, key):
    def emb(y, i):
        out = embed_frame(y, bits, p, i)
        if amp > 0: out = np.clip(np.rint(G.embed_pilots(out.astype(np.float32), y, key, amp, M["K_pilots"])), 0, 255).astype(np.uint8)
        return out
    return emb

def decode_arm(arm, tf, p, canvas, bits, ids, extra=0):
    if arm["name"] == "base":
        r1 = decode_file(tf, [("k", p, "none")], canvas, bits)["k"]
        cs = decode_closed_set(tf, p, canvas, ids, 6, 1e-3, extra)
        return {"sync": None, "exact": bool(r1["exact"]), "closed_hit": bool(cs["id"] == ids[0] and cs["accepted"]), "z": r1["mean_abs_z"], "closed_acc": bool(cs["accepted"]), "null_accepts": cs.get("null_accepts", 0), "null_tests": cs.get("null_tests", 0)}
    r = decode_geometric(tf, p, canvas, ids, M["K_pilots"], 30, 6, 1e-3, bits, "pilot", extra)
    return {"sync": r["sync"], "exact": bool(r.get("exact", False)), "closed_hit": bool(r.get("cs_id") == ids[0] and r.get("cs_accepted", False)), "z": r.get("mean_abs_z"), "closed_acc": bool(r.get("cs_accepted", False)), "null_accepts": r.get("null_accepts", 0), "null_tests": r.get("null_tests", 0)}

def job(a):
    c, arm = a["clip"], a["arm"]; src = c["src"]; canvas = tuple(a["canvas"]); W, H = canvas
    tmp = os.path.join(WORK, f"{src}_{arm['name']}"); os.makedirs(tmp, exist_ok=True)
    unmarked, other, marked = (os.path.join(WORK, f"{src}_unmarked.mp4"), os.path.join(WORK, f"{src}_other.mp4"), os.path.join(tmp, "m.mp4"))
    fps = video_io.probe(unmarked)["fps"]
    bits = payload.pack(M["content_id"]); p = P(M["key"], canvas)
    lab.mark_clip(unmarked, marked, make_embed(p, arm["pilot_amp"], bits, M["key"]), W, H, crf=M["export_crf"])
    ids = [M["content_id"]] + [int(x) for x in np.random.default_rng(a["seed"]).choice(1 << 28, size=999, replace=False)]
    rows = []; base = dict(source=src, arm=arm["name"])
    for tn in CFG["transforms"]:
        tf = os.path.join(tmp, tn + ".mp4")
        try:
            transform(tn, marked, other, tf, W, H, fps); r = decode_arm(arm, tf, p, canvas, bits, ids)
        except Exception as e:
            r = {"sync": None, "exact": False, "closed_hit": False, "error": str(e)[:200]}
        rows.append({**base, "kind": "decode", "transform": tn, "geometric": tn in CFG["geometric_transforms"], **r})
        if os.path.exists(tf): os.remove(tf)
    if arm["name"] == CFG["controls"]["arm"]:
        for tn in CFG["controls"]["unmarked_through"]:
            tf = os.path.join(tmp, "c_" + tn + ".mp4")
            try:
                transform(tn, unmarked, other, tf, W, H, fps); r = decode_arm(arm, tf, p, canvas, None, ids, CFG["controls"]["extra_decoy_keys"])
            except Exception as e:
                r = {"error": str(e)[:200], "closed_acc": False}
            rows.append({**base, "kind": "control", "transform": tn, "sync": r.get("sync"), "accepted": bool(r.get("closed_acc", False)), "null_accepts": r.get("null_accepts", 0), "null_tests": r.get("null_tests", 0), **({"error": r["error"]} if "error" in r else {})})
            if os.path.exists(tf): os.remove(tf)
    return rows

if __name__ == "__main__":
    jobs = []
    for i, c in enumerate(CFG["clips"]):
        un = os.path.join(WORK, f"{c['src']}_unmarked.mp4"); ot = os.path.join(WORK, f"{c['src']}_other.mp4")
        canvas = lab.make_clip(c["src"], c["start"], c["dur"], un)
        info = video_io.probe(un)
        lab.make_clip(c["other"], 0.0, 5.2, ot, canvas=canvas, fps=info["fps"], crop_to_canvas=False)
        for arm in CFG["arms"]:
            jobs.append({"clip": c, "arm": arm, "canvas": list(canvas), "seed": 3500 + i})
    lab.run_jobs(jobs, job, os.path.join(HERE, "results.jsonl"), workers=int(os.environ.get("W", "4")), header=lab.env_header({"exp": "EXP-035", "jobs": len(jobs)}), label="edit", mem_gb=5)
