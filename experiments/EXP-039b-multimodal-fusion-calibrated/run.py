#!/usr/bin/env python3
"""EXP-039b runner: video jobs (clip x alpha), audio jobs (host x level), end-to-end muxed jobs. Writes per-stream z vectors; pairing and fusion are done in analyze.py."""
import importlib.util, json, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, video_io, fec, audio_v2 as A2, fusion
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.pipeline import decode_closed_set
_s = importlib.util.spec_from_file_location("e34run", os.path.join(ROOT, "experiments", "EXP-034-audio-whitened", "run.py")); E34 = importlib.util.module_from_spec(_s); _s.loader.exec_module(E34)
CFG = json.load(open(os.path.join(HERE, "config.json"))); MV = CFG["marker"]["video"]; FS = CFG["marker"]["audio"]["fs"]
WORK = "/tmp/exp039b"; SRC = "/tmp/exp029"; AUD = "/tmp/aud_corpus"
CID = int(np.random.default_rng(CFG["marker"]["content_id_seed"]).integers(0, 1 << 28)); BITS = payload.pack(CID)
IDS = [CID] + [int(x) for x in np.random.default_rng(3940).choice(1 << 28, size=999, replace=False)]
N_CAL, N_NULL = 6, 8
def vkey(src, st): return f"{CFG['marker']['key_prefix']}-v-{src}-{st}"
def akey(host): return f"{CFG['marker']['key_prefix']}-a-{host}"
def P(key, canvas, alpha): return Params(method="ss", strength=alpha, key=key, width=canvas[0], height=canvas[1], n_pos=MV["n_pos"], masking=True, temporal=MV["temporal"], fec=MV["fec"], mask_floor=MV["floor"])
def vz(path, p, canvas):
    r = decode_closed_set(path, p, canvas, IDS, N_CAL, 1e-3, N_NULL, return_decoy_z=True)
    z = np.asarray(r["z"], dtype=np.float64); u = payload.unpack(fec.decode_soft(-z))
    return {"z": [round(float(v), 3) for v in z], "decoy_z": [[round(float(v), 3) for v in d] for d in r["decoy_z"]], "sigma": float(r["sigma_null"]),
            "exact": bool(u["crc_ok"] and u["version"] == payload.VERSION and u["content_id"] == CID), "closed_hit": bool(r["id"] == CID and r["accepted"]), "closed_acc": bool(r["accepted"])}
def video_job(a):
    src, st, alpha = a["src"], a["start"], a["alpha"]; canvas = tuple(a["canvas"]); W, H = canvas
    tmp = os.path.join(WORK, f"v_{src}_{st}_{alpha}"); os.makedirs(tmp, exist_ok=True); rows = []
    p = P(vkey(src, st), canvas, alpha)
    for kind, base in (("video", None), ("video_unmarked", a["unmarked"])):
        if kind == "video_unmarked" and alpha != CFG["video_alphas"][0]: continue            # one unmarked control per clip (alpha irrelevant)
        if base is None:
            base = os.path.join(tmp, "m.mp4"); lab.mark_clip(a["clip"], base, lambda y, i: embed_frame(y, BITS, p, i), W, H, crf=MV["export_crf"])
        for tp in CFG["transform_pairs"]:
            tf = os.path.join(tmp, f"{kind}_{tp['name']}.mp4")
            try: lab.apply_panel(tp["video"], base, tf); r = vz(tf, p, canvas)
            except Exception as e: r = {"z": None, "error": str(e)[:200]}
            rows.append({"kind": kind, "src": src, "start": st, "alpha": alpha if kind == "video" else None, "pair": tp["name"], **r})
            if os.path.exists(tf): os.remove(tf)
    shutil.rmtree(tmp, ignore_errors=True); return rows
def adec(y, tp, tag, key):
    yo = E34.apply(tp["audio"], y, tag)
    z, lag, sc = A2.symbol_stats(yo, FS, key, 0.0, True, sync="noncoherent")
    if z is None: return {"z": None, "exact": False}
    zd = A2.null_z(yo, FS, key, N_CAL + N_NULL, sync="noncoherent")       # selection-matched null: every decoy key runs its own sync search
    b, ok, cid = A2.decode_z(z)
    return {"z": [round(float(v), 3) for v in z], "decoy_z": [[round(float(v), 3) for v in d] for d in zd], "lag": int(lag), "exact": bool(ok and cid == CID)}
def audio_job(a):
    host, level = a["host"], a["level"]; x = np.fromfile(os.path.join(AUD, host + ".f32"), dtype=np.float32).astype(np.float64); key = akey(host); rows = []
    y = A2.embed(x, FS, BITS, key, float(level), 0.0) if level != "unmarked" else x
    for tp in CFG["transform_pairs"]:
        try: r = adec(y, tp, f"e39_{host}_{level}_{tp['name']}", key)
        except Exception as e: r = {"z": None, "error": str(e)[:200]}
        rows.append({"kind": "audio" if level != "unmarked" else "audio_unmarked", "host": host, "level": None if level == "unmarked" else level, "pair": tp["name"], **r})
    return rows
def e2e_job(a):
    src, st, host = a["src"], a["start"], a["host"]; canvas = tuple(a["canvas"]); W, H = canvas; tp = [t for t in CFG["transform_pairs"] if t["name"] == "harsh"][0]
    tmp = os.path.join(WORK, f"e_{src}_{st}"); os.makedirs(tmp, exist_ok=True); p = P(vkey(src, st), canvas, 3.0); key = akey(host)
    m = os.path.join(tmp, "m.mp4"); lab.mark_clip(a["clip"], m, lambda y, i: embed_frame(y, BITS, p, i), W, H, crf=MV["export_crf"])
    x = np.fromfile(os.path.join(AUD, host + ".f32"), dtype=np.float32).astype(np.float64); y = A2.embed(x, FS, BITS, key, -50.0, 0.0)
    af = os.path.join(tmp, "a.f32"); y.astype(np.float32).tofile(af); out = os.path.join(tmp, "e2e.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-stream_loop", "3", "-i", m, "-f", "f32le", "-ar", str(FS), "-ac", "1", "-i", af, "-map", "0:v", "-map", "1:a",
           "-c:v", "libx264", "-preset", "medium", "-crf", "36", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "32k", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: return [{"kind": "e2e", "src": src, "start": st, "host": host, "error": r.stderr[-300:]}]
    rv = vz(out, p, canvas); wav = os.path.join(tmp, "x.f32")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-vn", "-f", "f32le", "-ar", str(FS), "-ac", "1", wav], check=True)
    yo = np.fromfile(wav, dtype=np.float32).astype(np.float64)
    z, lag, sc = A2.symbol_stats(yo, FS, key, 0.0, True, sync="noncoherent")
    zd = A2.null_z(yo, FS, key, N_CAL + N_NULL, sync="noncoherent") if z is not None else []
    ra = {"z": None, "exact": False} if z is None else {"z": [round(float(v), 3) for v in z], "decoy_z": [[round(float(v), 3) for v in d] for d in zd], "lag": int(lag), "exact": bool(A2.decode_z(z)[1] and A2.decode_z(z)[2] == CID)}
    shutil.rmtree(tmp, ignore_errors=True)
    return [{"kind": "e2e", "src": src, "start": st, "host": host, "video": rv, "audio": ra}]
def job(a): return {"v": video_job, "a": audio_job, "e": e2e_job}[a["t"]](a)
def build_jobs():
    jobs = []; os.makedirs(WORK, exist_ok=True)
    for src, st in CFG["video_clips"]:
        canvas = lab.native_canvas(src)
        base = dict(t="v", src=src, start=st, canvas=canvas, clip=f"{SRC}/clip_{src}_{st}.mp4", unmarked=f"{SRC}/unmarked_{src}_{st}.mp4")
        for al in CFG["video_alphas"]: jobs.append({**base, "alpha": al})
    for h in CFG["audio_hosts"]:
        for L in CFG["audio_levels_db"] + ["unmarked"]: jobs.append(dict(t="a", host=h, level=L))
    for i, (src, st) in enumerate(CFG["video_clips"]):
        jobs.append(dict(t="e", src=src, start=st, host=CFG["audio_hosts"][i], canvas=lab.native_canvas(src), clip=f"{SRC}/clip_{src}_{st}.mp4"))
    return jobs
if __name__ == "__main__":
    jobs = build_jobs()
    lab.run_jobs(jobs, job, os.path.join(HERE, "results.jsonl"), int(os.environ.get("W", "2")), header=lab.env_header({"exp": "EXP-039b", "jobs": len(jobs), "cid": CID}), label="fuse", mem_gb=5)
