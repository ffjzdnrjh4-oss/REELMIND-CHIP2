#!/usr/bin/env python3
"""EXP-047 runner: W=2 python3 run.py (no resume: a restart re-runs everything). Hosts in /tmp/aud_corpus; results.jsonl next to this file."""
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, audio_v2 as A2, audio_rate as AR, audio_codecs
CFG = json.load(open(os.path.join(HERE, "config.json"))); FS = CFG["marker"]["fs"]; CID = CFG["marker"]["content_id"]; KEY0 = CFG["marker"]["key_prefix"]


def load(name):
    return np.fromfile(os.path.join("/tmp/aud_corpus", name + ".f32"), dtype=np.float32).astype(np.float64)


def retime(y, hz):
    if hz == FS:
        return y
    p = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-f", "f32le", "-ar", str(FS), "-ac", "1", "-i", "-", "-af", f"asetrate={hz},aresample={FS}", "-f", "f32le", "-ar", str(FS), "-ac", "1", "-"],
                       input=y.astype(np.float32).tobytes(), capture_output=True)
    if p.returncode:
        raise RuntimeError(p.stderr[-200:])
    return np.frombuffer(p.stdout, dtype=np.float32).astype(np.float64)


def decode(yc, key, hz):
    out = {}
    t = time.time(); z, lag, sc = A2.symbol_stats(yc, FS, key, 0.0, True); dt = time.time() - t
    if z is None:
        out["fixed"] = {"ok": False, "det": False, "t": dt}
    else:
        b, ok, cid = A2.decode_z(z); out["fixed"] = {"ok": bool(ok and cid == CID), "det": bool(ok), "wrong_id": bool(ok and cid != CID), "lag": int(lag), "t": dt}
    t = time.time(); z, lag, eps, M = AR.symbol_stats_rate(yc, FS, key, max_lag_s=2.0); dt = time.time() - t
    if z is None:
        out["rate"] = {"ok": False, "det": False, "t": dt}
    else:
        b, ok, cid = A2.decode_z(z)
        out["rate"] = {"ok": bool(ok and cid == CID), "det": bool(ok), "wrong_id": bool(ok and cid != CID), "lag": int(lag), "eps": float(eps), "eps_true": FS / hz - 1.0, "t": dt}
    return out


def flat(base, d):
    r = dict(base)
    for v, x in d.items():
        for k, val in x.items():
            r[f"{v}_{k}"] = val
    return r


def job(a):
    host, rows = a["host"], []; x = load(host); key = f"{KEY0}-{host}"; bits = payload.pack(CID); st = int(CFG["marker"]["start_s"] * FS)
    t1, t2 = CFG["asetrate_hz"]["tier1"], CFG["asetrate_hz"]["tier2"]
    for L in CFG["levels_db"]:
        y = A2.embed(x, FS, bits, key, float(L), 0.0, start=st)
        for hz in t1 + t2:
            yr = retime(y, hz)
            for c in CFG["codecs"]:
                rows.append(flat(dict(host=host, level=L, hz=hz, codec=c, tier=1 if hz in t1 else 2, kind="decode"), decode(audio_codecs.roundtrip(yr, FS, c), key, hz)))
    y = A2.embed(x, FS, bits, key, -32.0, 0.0, start=st)
    for hz in (48000, 48034):
        yr, xr = retime(y, hz), retime(x, hz)
        for c in CFG["codecs"]:
            yc = audio_codecs.roundtrip(yr, FS, c); xc = audio_codecs.roundtrip(xr, FS, c)
            rows.append(flat(dict(host=host, hz=hz, codec=c, kind="control_wrongkey"), decode(yc, key + "-wrong", hz)))
            rows.append(flat(dict(host=host, hz=hz, codec=c, kind="control_unmarked"), decode(xc, key, hz)))
            z = AR.symbol_stats_rate(xc, FS, key, max_lag_s=2.0)[0]
            zd = [AR.symbol_stats_rate(xc, FS, f"{key}|nulldecoy{i}", max_lag_s=2.0)[0] for i in range(6)]
            zd = [v for v in zd if v is not None]
            rows.append(dict(host=host, hz=hz, codec=c, kind="null_scale", true_rms=float(np.sqrt(np.mean(np.square(z)))) if z is not None else None,
                             decoy_rms=float(np.sqrt(np.mean(np.square(np.array(zd))))) if zd else None))
    return rows


if __name__ == "__main__":
    jobs = [dict(host=h) for h in CFG["hosts"]]
    lab.run_jobs(jobs, job, os.path.join(HERE, "results.jsonl"), int(os.environ.get("W", "2")), header=lab.env_header({"exp": "EXP-047", "jobs": len(jobs)}), label="rate", mem_gb=6)
    print("done")
