#!/usr/bin/env python3
"""EXP-044 runner: python3 run.py [--workers 2]. Hosts in /tmp/aud_corpus (+ /tmp/aud_corpus2); results.jsonl next to this file."""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, audio_v2 as A2, audio_codecs
CFG = json.load(open(os.path.join(HERE, "config.json"))); FS = CFG["marker"]["fs"]; CID = CFG["marker"]["content_id"]; KEY0 = CFG["marker"]["key_prefix"]
VAR = {k: v["max_lag_s"] for k, v in CFG["variants"].items()}


def load(name):
    if name.startswith("cat_"):
        a, b = {"cat_tonal_flite": ("tonal", "flite"), "cat_music_babble": ("music_synth", "babble")}[name]; return np.concatenate([load(a), load(b)])
    for d in ("/tmp/aud_corpus", "/tmp/aud_corpus2"):
        p = os.path.join(d, name + ".f32")
        if os.path.exists(p): return np.fromfile(p, dtype=np.float32).astype(np.float64)
    raise FileNotFoundError(name)


def decode(yc, key):
    out = {}
    for v, ml in VAR.items():
        t = time.time(); z, lag, sc = A2.symbol_stats(yc, FS, key, 0.0, True, max_lag_s=ml); dt = time.time() - t
        if z is None: out[v] = {"ok": False, "det": False, "t": dt}; continue
        b, ok, cid = A2.decode_z(z); out[v] = {"ok": bool(ok and cid == CID), "det": bool(ok), "wrong_id": bool(ok and cid != CID), "lag": int(lag), "t": dt}
    return out


def flat(base, d):
    r = dict(base)
    for v, x in d.items():
        for k, val in x.items(): r[f"{v}_{k}"] = val
    return r


def job(a):
    host, rows = a["host"], []; x = load(host); key = f"{KEY0}-{host}"; bits = payload.pack(CID)
    if a["part"] == 1:
        for L in CFG["part1_no_harm"]["levels_db"]:
            y = A2.embed(x, FS, bits, key, float(L), 0.0, start=int(CFG["marker"]["start_s_part1"] * FS))
            for c in CFG["part1_no_harm"]["codecs"]:
                rows.append(flat(dict(part=1, host=host, level=L, codec=c, kind="decode"), decode(audio_codecs.roundtrip(y, FS, c), key)))
        y = A2.embed(x, FS, bits, key, -32.0, 0.0, start=int(CFG["marker"]["start_s_part1"] * FS))
        for c in CFG["part1_no_harm"]["codecs"]:
            yc = audio_codecs.roundtrip(y, FS, c); xc = audio_codecs.roundtrip(x, FS, c)
            rows.append(flat(dict(part=3, host=host, codec=c, kind="control_wrongkey"), decode(yc, key + "-wrong")))
            rows.append(flat(dict(part=3, host=host, codec=c, kind="control_unmarked"), decode(xc, key)))
            nulls = {}
            for v, ml in VAR.items():
                z, lag, _ = A2.symbol_stats(xc, FS, key, 0.0, True, max_lag_s=ml)
                zd = A2.null_z(xc, FS, key, 6, max_lag_s=ml) if z is not None else []
                nulls[v] = {"true_rms": float(np.sqrt(np.mean(np.square(z)))) if z is not None else None, "decoy_rms": float(np.sqrt(np.mean(np.square(np.array(zd))))) if len(zd) else None}
            rows.append(dict(part=3, host=host, codec=c, kind="null_scale", **{f"{v}_{k}": val for v, d in nulls.items() for k, val in d.items()}))
    else:
        for L in CFG["part2_trimmed"]["levels_db"]:
            y = A2.embed(x, FS, bits, key, float(L), 0.0, start=int(CFG["marker"]["start_s_part2"] * FS), repeats=CFG["marker"]["repeats_part2"])
            for tr in CFG["part2_trimmed"]["trim_s"]:
                yt = y[int(tr * FS):]
                for c in CFG["part2_trimmed"]["codecs"]:
                    rows.append(flat(dict(part=2, host=host, level=L, trim=tr, codec=c, kind="decode"), decode(audio_codecs.roundtrip(yt, FS, c), key)))
    return rows


if __name__ == "__main__":
    jobs = [dict(part=1, host=h) for h in CFG["part1_no_harm"]["hosts"]] + [dict(part=2, host=h) for h in CFG["part2_trimmed"]["hosts"]]
    lab.run_jobs(jobs, job, os.path.join(HERE, "results.jsonl"), int(os.environ.get("W", "2")), header=lab.env_header({"exp": "EXP-044", "jobs": len(jobs)}), label="lag", mem_gb=6)
    print("done")
