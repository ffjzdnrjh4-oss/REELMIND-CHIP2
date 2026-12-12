#!/usr/bin/env python3
import json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, perceptual, video_io, fec, informed
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.pipeline import decode_closed_set
CFG = json.load(open(os.path.join(HERE, "config.json"))); M = CFG["marker"]; WORK = "/tmp/exp038"; SRC = "/tmp/exp029"
def P(key, canvas, alpha): return Params(method="ss", strength=alpha, key=key, width=canvas[0], height=canvas[1], n_pos=M["n_pos"], masking=True, temporal=M["temporal"], fec=M["fec"], mask_floor=M["floor"])
def mark(unmarked, dst, p, bits, gains=None):
    lab.mark_clip(unmarked, dst, lambda y, i: embed_frame(y, bits, p, i, symbol_gain=gains), p.width, p.height, crf=M["export_crf"])
def analyse(tf, p, canvas, ids, truth_pm1, extra=0):
    r = decode_closed_set(tf, p, canvas, ids, 6, 1e-3, extra)
    z = np.asarray(r["z"], dtype=np.float64)
    bits = fec.decode_soft(-z); u = payload.unpack(bits); exact = bool(u["crc_ok"] and u["version"] == payload.VERSION and u["content_id"] == ids[0])
    ser = float(np.mean(np.sign(z) != truth_pm1))
    return {"exact": exact, "closed_hit": bool(r["id"] == ids[0] and r["accepted"]), "closed_acc": bool(r["accepted"]), "ser": ser, "ratio": float(r["score"] / max(r["threshold"], 1e-9)), "null_accepts": r.get("null_accepts", 0), "null_tests": r.get("null_tests", 0)}
def job(a):
    src, st, arm = a["src"], a["start"], a["arm"]; canvas = tuple(a["canvas"]); W, H = canvas
    tmp = os.path.join(WORK, f"{src}_{st}_{arm['name']}"); os.makedirs(tmp, exist_ok=True); marked = os.path.join(tmp, "m.mp4")
    p = P(a["key"], canvas, arm["alpha"]); bits = payload.pack(a["cid"]); truth = informed.coded_pm1(bits)
    gains = None; extra = {}
    if arm["informed"]:
        zh = informed.host_symbol_z(a["unmarked"], p)
        pre = os.path.join(tmp, "pre.mp4"); mark(a["unmarked"], pre, p, bits)
        from reelmind_chip.detector import Detector
        d = Detector(p)
        for i, (y, _, _) in enumerate(video_io.read_frames(pre)): d.update(y, i)
        zm = np.asarray(d.result().z); m = informed.signal_scale(zm, zh, truth)
        gains = informed.symbol_gains(truth, zh, m, arm.get("kappa", 1.0)); os.remove(pre)
        extra = {"m_signal": m, "host_z_rms": float(np.sqrt(np.mean(zh ** 2))), "gain_min": float(gains.min()), "gain_max": float(gains.max()), "host_helps_frac": float(np.mean(truth * zh > 0))}
    mark(a["unmarked"], marked, p, bits, gains)
    v = perceptual.video_visibility(a["unmarked"], marked, step=6, max_frames=8)
    base = dict(source=src, start=st, arm=arm["name"])
    rows = [{**base, "kind": "visibility", **v, **extra, "size_ratio": os.path.getsize(marked) / os.path.getsize(a["unmarked"])}]
    ids = [a["cid"]] + [int(x) for x in np.random.default_rng(a["seed"]).choice(1 << 28, size=999, replace=False)]
    for tn in TFS:
        tf = os.path.join(tmp, tn + ".mp4")
        try: lab.apply_panel(tn, marked, tf); r = analyse(tf, p, canvas, ids, truth)
        except Exception as e: r = {"exact": False, "closed_hit": False, "ser": 0.5, "error": str(e)[:200]}
        rows.append({**base, "kind": "decode", "transform": tn, **r})
        if os.path.exists(tf): os.remove(tf)
    if arm["name"] == CFG["controls"]["arm"]:
        for tn in [t for t in CFG["controls"]["unmarked_true_key"] if t in TFS]:
            tf = os.path.join(tmp, "c_" + tn + ".mp4")
            try:
                lab.apply_panel(tn, a["unmarked"], tf); r = analyse(tf, p, canvas, ids, truth, 8)
                rows.append({**base, "kind": "control", "transform": tn, "accepted": r["closed_acc"], "null_accepts": r["null_accepts"], "null_tests": r["null_tests"]})
            except Exception as e: rows.append({**base, "kind": "control", "transform": tn, "accepted": False, "error": str(e)[:200]})
            if os.path.exists(tf): os.remove(tf)
    shutil.rmtree(tmp, ignore_errors=True); return rows
ONLY = os.environ.get("ONLY_TF")  # amendment: re-run only these transforms (comma list), e.g. ONLY_TF=none after the KeyError fix
TFS = ONLY.split(",") if ONLY else CFG["transforms"]
OUT = "results_" + ONLY.replace(",", "+") + ".jsonl" if ONLY else "results.jsonl"
def build_jobs():
    rng = np.random.default_rng(38); jobs = []; os.makedirs(WORK, exist_ok=True)
    for src, st in CFG["clips"]:
        canvas = lab.native_canvas(src); cid = int(rng.integers(0, 1 << 28))
        for arm in CFG["arms"]:
            jobs.append(dict(src=src, start=st, canvas=canvas, clip=f"{SRC}/clip_{src}_{st}.mp4", unmarked=f"{SRC}/unmarked_{src}_{st}.mp4", arm=arm, cid=cid, key=f"exp038-{src}-{st}", seed=int(rng.integers(0, 2**31))))
    return jobs
if __name__ == "__main__":
    jobs = build_jobs()
    lab.run_jobs(jobs, job, os.path.join(HERE, OUT), int(os.environ.get("W", "4")), header=lab.env_header({"exp": "EXP-038", "jobs": len(jobs)}), label="inf", mem_gb=5)
