#!/usr/bin/env python3
import json, os, subprocess, sys, wave
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, perceptual, audio_marker as AM, audio_v2 as A2, closed_set as cs
CFG = json.load(open(os.path.join(HERE, "config.json"))); FS = CFG["sources"]["fs"]; KEY = CFG["marker"]["key"]; CID = CFG["marker"]["content_id"]
WORK = "/tmp/exp034"; SRC = "/tmp/aud_corpus"
os.makedirs(WORK, exist_ok=True)

def write_wav(path, y):
    import struct
    y32 = np.asarray(y, dtype="<f4")
    hdr = b"RIFF" + struct.pack("<I", 36 + y32.nbytes) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 3, 1, FS, FS * 4, 4, 32) + b"data" + struct.pack("<I", y32.nbytes)
    with open(path, "wb") as f:
        f.write(hdr); f.write(y32.tobytes())

def ff(y, tag, filt=None, codec=None, ext="m4a", sr_out=FS):
    inp = os.path.join(WORK, f"{tag}_in.wav"); write_wav(inp, y)
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", inp]
    if filt: cmd += ["-af", filt]
    if codec is None: ext = "wav"
    mid = os.path.join(WORK, f"{tag}_mid.{ext}")
    cmd += (codec or ["-c:a", "pcm_f32le"]) + [mid]
    subprocess.run(cmd, check=True)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mid, "-ac", "1", "-ar", str(sr_out), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    for p in (inp, mid):
        try: os.remove(p)
        except OSError: pass
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)

def pink(n, seed):
    r = np.random.default_rng(seed).standard_normal(n); X = np.fft.rfft(r); f = np.fft.rfftfreq(n, 1 / FS); X[1:] /= np.sqrt(f[1:])
    p = np.fft.irfft(X, n); return p / np.sqrt(np.mean(p ** 2))

def add_noise(y, snr_db, seed):
    rms = np.sqrt(np.mean(y ** 2)); return y + pink(len(y), seed) * rms * 10 ** (-snr_db / 20.0)

AAC = lambda b: ["-c:a", "aac", "-b:a", b]
def apply(name, y, tag):
    if name == "none": return y.astype(np.float64)
    if name == "aac128": return ff(y, tag, codec=AAC("128k"))
    if name == "aac64": return ff(y, tag, codec=AAC("64k"))
    if name == "aac32": return ff(y, tag, codec=AAC("32k"))
    if name == "mp3_64": return ff(y, tag, codec=["-c:a", "libmp3lame", "-b:a", "64k"], ext="mp3")
    if name == "opus24": return ff(y, tag, codec=["-c:a", "libopus", "-b:a", "24k"], ext="opus")
    if name == "sr22k": return ff(y, tag, filt="aresample=22050,aresample=48000")
    if name == "lp3k5": return ff(y, tag, filt="lowpass=f=3500", codec=AAC("64k"))
    if name == "loudnorm_aac64": return ff(y, tag, filt="loudnorm=I=-16:TP=-1.5:LRA=11", codec=AAC("64k"))
    if name == "gain_comp_aac64": return ff(y, tag, filt="volume=-12dB,acompressor=threshold=0.05:ratio=4:attack=20:release=250", codec=AAC("64k"))
    if name == "noise20_aac64": return ff(add_noise(y, 20, 11), tag, codec=AAC("64k"))
    if name == "echo_aac64": return ff(y, tag, filt="aecho=0.8:0.6:40|70:0.4|0.3", codec=AAC("64k"))
    if name == "phone_aac32": return ff(y, tag, filt="highpass=f=300,lowpass=f=3400", codec=AAC("32k"))
    if name == "bed_aac64": return ff(y + pink(len(y), 12) * np.sqrt(np.mean(y ** 2)) * 10 ** (-12 / 20.0), tag, codec=AAC("64k"))
    if name == "delay0p7": return np.concatenate([np.zeros(int(0.7 * FS)), y.astype(np.float64)])
    if name == "speed1p03": return ff(y, tag, filt="atempo=1.03")
    if name == "room_mic":
        z = ff(y, tag + "a", filt="lowpass=f=5000,aecho=0.6:0.5:90|200:0.3|0.2"); return ff(add_noise(z, 15, 13), tag + "b", codec=AAC("64k"))
    raise KeyError(name)

def decoders(yo, key, ids, cb, n_extra=0):
    out = {}
    r1 = AM.detect(yo, FS, key); out["v1_ok"] = bool(r1["detected"] and r1["content_id"] == CID); out["v1_det"] = bool(r1["detected"]); out["v1_z"] = r1["mean_abs_z"]
    z, lag, sc = A2.symbol_stats(yo, FS, key, 0.0, False)
    if z is None: out.update(plain_ok=False, plain_det=False, plain_z=0.0)
    else:
        b, ok, cid = A2.decode_z(z); out.update(plain_ok=bool(ok and cid == CID), plain_det=bool(ok), plain_z=float(np.mean(np.abs(z))), plain_lag=int(lag))
    decoys = [f"{key}|decoy{i}" for i in range(6 + n_extra)]
    z, lag, sc, zd = A2.symbol_stats(yo, FS, key, 0.0, True, decoy_keys=decoys)
    if z is None: out.update(white_ok=False, white_det=False, white_z=0.0, closed_ok=False, closed_acc=False, sigma_null=None, lag=None); return out
    b, ok, cid = A2.decode_z(z); out.update(white_ok=bool(ok and cid == CID), white_det=bool(ok), white_z=float(np.mean(np.abs(z))), lag=int(lag), sync_score=float(sc))
    sigma = cs.calibrated_sigma(zd[:6]); idn = cs.identify(z, cb, ids, 1e-3, sigma)
    out.update(closed_ok=bool(idn["accepted"] and idn["id"] == CID), closed_acc=bool(idn["accepted"]), sigma_null=float(sigma))
    if n_extra:
        thr = idn["threshold"]; out["null_accepts"] = int(sum(1 for d in zd[6:] if float((cb @ np.asarray(d, dtype=np.float32)).max()) > thr)); out["null_tests"] = n_extra
    return out

def job(a):
    src, level = a["src"], a["level"]
    x = np.fromfile(os.path.join(SRC, src + ".f32"), dtype=np.float32).astype(np.float64)
    bits = payload.pack(CID); ids = [CID] + [int(v) for v in np.random.default_rng(a["seed"]).choice(1 << 28, size=999, replace=False)]; cb = cs.codebook(ids)
    rows = []; tag = f"{src}_{level if level != 'unmarked' else 'u'}"
    if level == "unmarked":
        for tn in CFG["controls"]["unmarked_true_key"]["transforms"]:
            yo = apply(tn, x, tag); rows.append({"source": src, "level": "unmarked", "kind": "control_unmarked", "transform": tn, **decoders(yo, KEY, ids, cb, 8)})
        return rows
    y = AM.embed(x, FS, bits, KEY, float(level)); assert np.allclose(y, A2.embed(x, FS, bits, KEY, float(level), 0.0), atol=1e-6)
    aud = perceptual.audio_audibility(x, y, FS)
    rows.append({"source": src, "level": level, "kind": "audibility", **{k: aud[k] for k in ("frac_above_mask", "nmr_p95_db", "nmr_median_db", "snr_a_db")}, "snr_db": AM.snr_db(x, y)})
    for tn in CFG["transforms"]:
        try:
            yo = apply(tn, y, tag + "_" + tn); r = decoders(yo, KEY, ids, cb)
        except Exception as e:
            r = {"error": str(e)[:200], "v1_ok": False, "plain_ok": False, "white_ok": False, "closed_ok": False}
        exp_lag = int(0.7 * FS) if tn == "delay0p7" else None
        rows.append({"source": src, "level": level, "kind": "decode", "transform": tn, "exp_lag": exp_lag, **r})
    if level in CFG["controls"]["marked_wrong_key"]["levels_db"]:
        for tn in CFG["controls"]["marked_wrong_key"]["transforms"]:
            yo = apply(tn, y, tag + "_w" + tn); r = decoders(yo, "exp034-wrong-key", ids, cb)
            rows.append({"source": src, "level": level, "kind": "control_wrongkey", "transform": tn, **r})
    return rows

if __name__ == "__main__":
    jobs = []
    for i, s in enumerate(CFG["sources"]["files"]):
        for L in CFG["levels_db"]:
            jobs.append({"src": s, "level": L, "seed": 1000 + i})
        jobs.append({"src": s, "level": "unmarked", "seed": 1000 + i})
    lab.run_jobs(jobs, job, os.path.join(HERE, "results.jsonl"), workers=int(os.environ.get("W", "2")), header=lab.env_header({"exp": "EXP-034", "jobs": len(jobs)}), label="aud")
