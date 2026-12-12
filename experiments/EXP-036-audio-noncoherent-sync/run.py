#!/usr/bin/env python3
import importlib.util, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, perceptual, audio_v2 as A2
_s = importlib.util.spec_from_file_location("e34run", os.path.join(ROOT, "experiments", "EXP-034-audio-whitened", "run.py")); E34 = importlib.util.module_from_spec(_s); _s.loader.exec_module(E34)
CFG = json.load(open(os.path.join(HERE, "config.json"))); FS = CFG["marker"]["fs"]; KEY = CFG["marker"]["key"]; CID = CFG["marker"]["content_id"]; SRC = "/tmp/aud_corpus"
SHORT = CFG["sources_short"]

def load(name): return np.fromfile(os.path.join(SRC, name + ".f32"), dtype=np.float32).astype(np.float64)

def bed_mix(y, bed_name, rel_db):
    bed = load(bed_name)[: len(y)]
    if len(bed) < len(y): bed = np.tile(bed, int(np.ceil(len(y) / len(bed))))[: len(y)]
    return y + bed * (np.sqrt(np.mean(y ** 2)) / np.sqrt(np.mean(bed ** 2))) * 10 ** (rel_db / 20.0)

def apply(tn, y, tag, src):
    if tn in ("bed0_aac64", "bed6_aac64"):
        bed_name = SHORT[(SHORT.index(src) + 3) % len(SHORT)] if src in SHORT else "user_b"
        return E34.apply("aac64", bed_mix(y, bed_name, 0.0 if tn == "bed0_aac64" else 6.0), tag)
    return E34.apply(tn, y, tag)

def decode(yo, key, reps=1, n_extra=0):
    out = {}
    for name, mode in (("white_pre", "preamble"), ("white_m", "coherent_m"), ("white_nc", "noncoherent")):
        t = time.time()
        z, lag, sc = A2.symbol_stats(yo, FS, key, 0.0, True, sync=mode, max_copies=reps)
        dt = time.time() - t
        if z is None: out.update({f"{name}_ok": False, f"{name}_det": False, f"{name}_z": 0.0, f"{name}_t": dt}); continue
        b, ok, cid = A2.decode_z(z)
        out.update({f"{name}_ok": bool(ok and cid == CID), f"{name}_det": bool(ok), f"{name}_z": float(np.mean(np.abs(z))), f"{name}_lag": int(lag), f"{name}_t": dt})
    return out

def job(a):
    src, level, reps, tag0 = a["src"], a["level"], a.get("reps", 1), f"e36_{a['src']}_{a['level']}_{a.get('reps', 1)}"
    x = load(src); bits = payload.pack(CID); rows = []
    if level == "unmarked":
        for tn in CFG["controls"]["unmarked_true_key"]["transforms"]:
            rows.append({"source": src, "level": "unmarked", "kind": "control_unmarked", "transform": tn, **decode(apply(tn, x, tag0 + tn, src), KEY)})
        return rows
    y = A2.embed(x, FS, bits, KEY, float(level), 0.0, repeats=reps)
    if reps == 1 and src in SHORT:
        aud = perceptual.audio_audibility(x, y, FS)
        rows.append({"source": src, "level": level, "kind": "audibility", **{k: aud[k] for k in ("frac_above_mask", "nmr_p95_db", "nmr_median_db", "snr_a_db")}})
    tfs = CFG["transforms_short"] if src in SHORT else CFG["sources_long"]["transforms"]
    for tn in tfs:
        try: r = decode(apply(tn, y, tag0 + tn, src), KEY, reps)
        except Exception as e: r = {"error": str(e)[:200], "white_pre_ok": False, "white_m_ok": False, "white_nc_ok": False}
        rows.append({"source": src, "level": level, "reps": reps, "kind": "decode", "transform": tn, "exp_lag": int(0.7 * FS) if tn == "delay0p7" else None, **r})
    if src in SHORT and level in CFG["controls"]["marked_wrong_key"]["levels_db"]:
        for tn in CFG["controls"]["marked_wrong_key"]["transforms"]:
            rows.append({"source": src, "level": level, "kind": "control_wrongkey", "transform": tn, **decode(apply(tn, y, tag0 + "w" + tn, src), "exp036-wrong-key")})
    return rows

if __name__ == "__main__":
    jobs = []
    for s in SHORT:
        for L in CFG["levels_db"]: jobs.append({"src": s, "level": L, "reps": 1})
        jobs.append({"src": s, "level": "unmarked"})
    for s in CFG["sources_long"]["files"]:
        for L in CFG["sources_long"]["levels_db"]:
            for r in CFG["sources_long"]["repeats"]: jobs.append({"src": s, "level": L, "reps": r})
    lab.run_jobs(jobs, job, os.path.join(HERE, "results.jsonl"), workers=int(os.environ.get("W", "2")), header=lab.env_header({"exp": "EXP-036", "jobs": len(jobs)}), label="nc")
