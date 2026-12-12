#!/usr/bin/env python3
"""EXP-040: full host x level x transform table with the v2 detector on 13 new hosts. Policies are evaluated offline in analyze.py."""
import importlib.util, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, perceptual, audio_v2 as A2
_s = importlib.util.spec_from_file_location("e34run", os.path.join(ROOT, "experiments", "EXP-034-audio-whitened", "run.py")); E34 = importlib.util.module_from_spec(_s); _s.loader.exec_module(E34)
CFG = json.load(open(os.path.join(HERE, "config.json"))); FS = CFG["marker"]["fs"]; SRC = "/tmp/aud_corpus2"
CID = int(np.random.default_rng(CFG["marker"]["content_id_seed"]).integers(0, 1 << 28)); BITS = payload.pack(CID)
HOSTS = ["user_c", "speech_c", "bbb_loop", "flite_kal", "flite_awb", "flite_rms", "flite_slt2", "babble", "speech_noise", "brown", "white", "music_synth", "crowd"]
def key(h): return f"{CFG['marker']['key_prefix']}-{h}"
def dec(yo, k):
    t = time.time(); z, lag, sc = A2.symbol_stats(yo, FS, k, 0.0, True, sync="noncoherent"); dt = time.time() - t
    if z is None: return {"ok": False, "det": False, "z": 0.0, "t": dt}
    b, ok, cid = A2.decode_z(z); return {"ok": bool(ok and cid == CID), "det": bool(ok), "z": float(np.mean(np.abs(z))), "lag": int(lag), "t": dt}
def apply(tn, y, tag): return E34.apply(tn, y, tag)
def job(h):
    x = np.fromfile(os.path.join(SRC, h + ".f32"), dtype=np.float32).astype(np.float64); k = key(h); rows = []
    for tn in CFG["controls"]["unmarked_true_key"]:
        rows.append({"host": h, "kind": "control_unmarked", "transform": tn, **dec(apply(tn, x, f"e40u_{h}_{tn}"), k)})
    for L in CFG["levels_db"]:
        y = A2.embed(x, FS, BITS, k, float(L), 0.0)
        aud = perceptual.audio_audibility(x, y, FS)
        rows.append({"host": h, "level": L, "kind": "audibility", **{q: aud[q] for q in ("frac_above_mask", "nmr_p95_db", "nmr_median_db", "snr_a_db")}})
        for tn in CFG["panel_transforms"] + CFG["heldout_transforms"]:
            try: r = dec(apply(tn, y, f"e40_{h}_{L}_{tn}"), k)
            except Exception as e: r = {"ok": False, "det": False, "error": str(e)[:200]}
            rows.append({"host": h, "level": L, "kind": "decode", "transform": tn, "role": "panel" if tn in CFG["panel_transforms"] else "heldout", **r})
        if L in CFG["controls"]["marked_wrong_key"]["levels_db"]:
            for tn in CFG["controls"]["marked_wrong_key"]["transforms"]:
                rows.append({"host": h, "level": L, "kind": "control_wrongkey", "transform": tn, **dec(apply(tn, y, f"e40w_{h}_{L}_{tn}"), "exp040-wrong-key")})
    return rows
if __name__ == "__main__":
    lab.run_jobs(HOSTS, job, os.path.join(HERE, "results.jsonl"), int(os.environ.get("W", "4")), header=lab.env_header({"exp": "EXP-040", "jobs": len(HOSTS), "cid": CID}), label="host")
