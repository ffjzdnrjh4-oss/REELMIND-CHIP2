#!/usr/bin/env python3
"""EXP-045 runner: python3 run.py [--workers 3] [--skip-done] [--out results.jsonl] [--only clip,...]
Clips: /tmp/exp042 (built by EXP-042's runner). Output rows next to this file. Config: config.json (pre-registered)."""
import argparse, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
from dataclasses import replace
import numpy as np
from reelmind_chip import payload, lab, video_io, dct, fec, closed_set as cs, perceptual
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame, get_layout
from reelmind_chip.detector import Detector
CFG = json.load(open(os.path.join(HERE, "config.json"))); M = CFG["marker"]
WORK = "/tmp/exp045"; SRC = "/tmp/exp042"; N_DECOY = 8


# ----------------------------------------------------------------------------- embedding
def luma_gain_grid(y, floor):
    """Per 8x8 luma block activity gain clip(std/6, floor, 2) (same rule as embedder.embed_frame, mask_ref 6)."""
    b = dct.to_blocks(y.astype(np.float32))
    return np.clip(b.reshape(b.shape[0], b.shape[1], -1).std(axis=2) / 6.0, floor, 2.0)


def chroma_region(W, H):
    return (W // 2) // 8 * 8, (H // 2) // 8 * 8


def chroma_params(key, plane, W, H, amp):
    wc, hc = chroma_region(W, H)
    return Params(method="ss", strength=float(amp), key=f"{key}|chroma-{plane}", width=wc, height=hc, n_pos=M["n_pos"], masking=False, temporal="static", fec=True)


def embed_plane(region, bits, p, frame_idx, gain):
    """Spread-spectrum embedding in one (cropped, multiple-of-8) plane with an external per-block gain (nby x nbx); same maths as embedder.embed_frame (ss)."""
    from reelmind_chip.spec import positions
    lay = get_layout(p)
    b = np.asarray(bits, dtype=np.int8)
    if p.fec and b.shape[0] != p.nbits:
        b = fec.encode(b)
    coefs = dct.dct_blocks(dct.to_blocks(region.astype(np.float32)))
    sgn = (2 * b[lay.bit_idx] - 1).astype(np.float32)[..., None] * lay.tsign(frame_idx)
    delta = p.strength * gain[..., None] * sgn * lay.signs[..., : p.n_pos]
    for j, (u, v) in enumerate(positions(p)):
        coefs[:, :, u, v] += delta[:, :, j]
    return np.clip(np.rint(dct.from_blocks(dct.idct_blocks(coefs))), 0, 255).astype(np.uint8)


def embed_clip(clip, dst, arm, bits, key, W, H, fps):
    lp = Params(method="ss", strength=float(arm["luma_alpha"]), key=key, width=W, height=H, n_pos=M["n_pos"], masking=True, temporal="static", fec=True, mask_floor=M["luma_floor"]) if arm["luma_alpha"] > 0 else None
    cps = {pl: chroma_params(key, pl, W, H, arm["chroma_amp"]) for pl in ("u", "v")} if arm["chroma_amp"] > 0 else None
    wc, hc = chroma_region(W, H)

    def gen():
        for i, (y, u, v) in enumerate(video_io.read_frames(clip)):
            if cps is not None:
                g = luma_gain_grid(y, M["chroma_floor"])
                gc = g[:2 * (hc // 8), :2 * (wc // 8)].reshape(hc // 8, 2, wc // 8, 2).mean(axis=(1, 3))
                u = u.copy(); v = v.copy()
                u[:hc, :wc] = embed_plane(u[:hc, :wc], bits, cps["u"], i, gc)
                v[:hc, :wc] = embed_plane(v[:hc, :wc], bits, cps["v"], i, gc)
            if lp is not None:
                y = embed_frame(y, bits, lp, i)
            yield y, u, v
    video_io.write_video(gen(), dst, W, H, fps, crf=M["export_crf"])


# ----------------------------------------------------------------------------- decoding
def decode(path, arm, key, canvas, ids, cid):
    """Closed-set + blind decode of a received file with the planes the arm carries. Returns dict."""
    W, H = canvas
    wc, hc = chroma_region(W, H)
    use_y, use_c = arm["luma_alpha"] > 0, arm["chroma_amp"] > 0
    nd = N_DECOY
    def keyset(suffix=""):
        return [f"{key}{suffix}"] + [f"{key}|decoy{i}{suffix}" for i in range(nd)]
    planes = {}
    if use_y:
        planes["y"] = [Detector(Params(method="ss", strength=1.0, key=k, width=W, height=H, n_pos=M["n_pos"], masking=True, temporal="static", fec=True)) for k in keyset()]
    if use_c:
        for pl in ("u", "v"):
            planes[pl] = [Detector(Params(method="ss", strength=1.0, key=k, width=wc, height=hc, n_pos=M["n_pos"], masking=False, temporal="static", fec=True)) for k in keyset(f"|chroma-{pl}")]
    info = video_io.probe(path)
    scale = None if (info["width"], info["height"]) == (W, H) else (W, H)
    n = 0
    for i, (y, u, v) in enumerate(video_io.read_frames(path, scale_to=scale)):
        src = {"y": y, "u": u[:hc, :wc], "v": v[:hc, :wc]}
        for pl, dets in planes.items():
            coefs = dets[0].coefs_for(src[pl])
            for d in dets:
                d.update_coefs(coefs, i)
        n += 1
    zs = []
    for k in range(nd + 1):
        S = sum(planes[pl][k].S for pl in planes); Q = sum(planes[pl][k].Q for pl in planes)
        zs.append(S / np.sqrt(np.maximum(Q, 1e-12)))
    z = zs[0]
    bits = fec.decode_soft(-z)
    u_ = payload.unpack(bits)
    exact = bool(u_["crc_ok"] and u_["version"] == payload.VERSION and u_["content_id"] == cid)
    sigma = cs.calibrated_sigma(zs[1:])
    cb = cs.codebook(ids)
    r = cs.identify(z, cb, ids, 1e-3, sigma)
    return dict(exact=exact, detected=bool(u_["crc_ok"] and u_["version"] == payload.VERSION), cs_accepted=r["accepted"], cs_id=r["id"], closed_hit=bool(r["accepted"] and r["id"] == cid),
                sigma_null=float(sigma), z_abs=float(np.mean(np.abs(z))), frames=n)


# ----------------------------------------------------------------------------- visibility proxies
def _gauss(a, sigma):
    r = max(1, int(3 * sigma)); x = np.arange(-r, r + 1); k = np.exp(-x ** 2 / (2 * sigma ** 2)); k /= k.sum()
    t = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode="reflect"), k, mode="valid"), 0, a)
    return np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode="reflect"), k, mode="valid"), 1, t)


def _lab(y, u, v):
    """BT.601 limited-range YUV420 -> RGB -> D65 CIELAB (float). Chroma upsampled by pixel replication (proxy only)."""
    h, w = y.shape
    uu = np.repeat(np.repeat(u.astype(np.float64), 2, 0), 2, 1)[:h, :w]; vv = np.repeat(np.repeat(v.astype(np.float64), 2, 0), 2, 1)[:h, :w]
    yy = (y.astype(np.float64) - 16) * 1.164383
    r = yy + 1.596027 * (vv - 128); g = yy - 0.391762 * (uu - 128) - 0.812968 * (vv - 128); b = yy + 2.017232 * (uu - 128)
    rgb = np.clip(np.stack([r, g, b], -1) / 255.0, 0, 1)
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    X = lin @ np.array([[0.4124564, 0.2126729, 0.0193339], [0.3575761, 0.7151522, 0.1191920], [0.1804375, 0.0721750, 0.9503041]])
    X = X / np.array([0.95047, 1.0, 1.08883])
    f = np.where(X > 216 / 24389, np.cbrt(X), (24389 / 27 * X + 16) / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def _psnr(a, b):
    mse = float(np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2))
    return 99.0 if mse <= 1e-12 else float(10 * np.log10(255.0 ** 2 / mse))


def proxies(unmarked, marked, step=6, max_frames=8):
    A = list(video_io.read_frames(unmarked)); B = list(video_io.read_frames(marked))
    idx = list(range(0, min(len(A), len(B)), step))[:max_frames]
    py, pu, pv, de, de95, des, des95 = [], [], [], [], [], [], []
    for i in idx:
        (ya, ua, va), (yb, ub, vb) = A[i], B[i]
        py.append(_psnr(ya, yb)); pu.append(_psnr(ua, ub)); pv.append(_psnr(va, vb))
        La, Lb = _lab(ya, ua, va), _lab(yb, ub, vb)
        d = np.sqrt(((La - Lb) ** 2).sum(-1)); de.append(float(d.mean())); de95.append(float(np.percentile(d, 95)))
        Ls = []
        for X in (La, Lb):
            Ls.append(np.stack([_gauss(X[..., 0], 0.7), _gauss(X[..., 1], 1.4), _gauss(X[..., 2], 1.4)], -1))
        ds = np.sqrt(((Ls[0] - Ls[1]) ** 2).sum(-1)); des.append(float(ds.mean())); des95.append(float(np.percentile(ds, 95)))
    m = lambda v: float(np.mean(v))
    return dict(psnr_y=m(py), psnr_u=m(pu), psnr_v=m(pv), dE76_mean=m(de), dE76_p95=m(de95), dE_sm_mean=m(des), dE_sm_p95=m(des95), frames_scored=len(idx))


# ----------------------------------------------------------------------------- jobs
def make_transform(name, src, dst):
    if name in lab.PANEL: lab.apply_panel(name, src, dst)
    elif name == "sat0.6_crf28": lab.ffmpeg_filter(src, dst, "eq=saturation=0.6", crf=28)
    elif name == "gray_crf28": lab.ffmpeg_filter(src, dst, "hue=s=0", crf=28)
    else: raise KeyError(name)


def all_transforms():
    t = CFG["transforms"]; return t["delivery"] + t["colour_edit"] + t["channel_control"]


def job(a):
    clip, arm = a["clip"], a["arm"]; canvas = tuple(a["canvas"]); W, H = canvas
    tmp = os.path.join(WORK, f"{clip}_{arm['name']}"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    base = dict(source=clip, arm=arm["name"]); marked = os.path.join(tmp, "m.mp4"); bits = payload.pack(a["cid"]); key = a["key"]
    ids = [a["cid"]] + [int(x) for x in np.random.default_rng(a["seed"]).choice(1 << 28, size=999, replace=False) if int(x) != a["cid"]][:999]
    rows = []
    try:
        embed_clip(a["clip_path"], marked, arm, bits, key, W, H, a["fps"])
    except Exception as e:
        return [{**base, "kind": "error", "stage": "embed", "error": repr(e)[:300]}]
    try:
        q = proxies(a["unmarked"], marked); wat = {}
        if arm["luma_alpha"] > 0:
            v = perceptual.video_visibility(a["unmarked"], marked, step=6, max_frames=8); wat = {f"vis_{k}": val for k, val in v.items() if isinstance(val, (int, float))}
        rows.append({**base, "kind": "quality", **q, **wat, "size_ratio": os.path.getsize(marked) / os.path.getsize(a["unmarked"])})
    except Exception as e:
        rows.append({**base, "kind": "error", "stage": "proxies", "error": repr(e)[:300]})
    for tn in all_transforms():
        tf = os.path.join(tmp, f"{tn}.mp4")
        try:
            make_transform(tn, marked, tf); r = decode(tf, arm, key, canvas, ids, a["cid"]); rows.append({**base, "kind": "decode", "transform": tn, **r})
        except Exception as e:
            rows.append({**base, "kind": "error", "stage": "decode", "transform": tn, "error": repr(e)[:300]})
    # controls: unmarked export through crf28 / sat0.6_crf28 decoded with the true key; marked crf28 decoded with a wrong key
    for tn in ("crf28", "sat0.6_crf28"):
        try:
            uf = os.path.join(tmp, f"u_{tn}.mp4"); make_transform(tn, a["unmarked"], uf)
            r = decode(uf, arm, key, canvas, ids, a["cid"]); rows.append({**base, "kind": "control", "control": "unmarked", "transform": tn, "accepted": bool(r["cs_accepted"]), "blind_detected": r["detected"], "z_abs": r["z_abs"]})
        except Exception as e:
            rows.append({**base, "kind": "error", "stage": "control", "transform": tn, "error": repr(e)[:300]})
    try:
        r = decode(os.path.join(tmp, "crf28.mp4"), arm, key + "|WRONG", canvas, ids, a["cid"]); rows.append({**base, "kind": "control", "control": "wrongkey", "transform": "crf28", "accepted": bool(r["cs_accepted"]), "blind_detected": r["detected"], "z_abs": r["z_abs"]})
    except Exception as e:
        rows.append({**base, "kind": "error", "stage": "control", "error": repr(e)[:300]})
    shutil.rmtree(tmp, ignore_errors=True)
    return rows


def make_jobs(only=None):
    rng = np.random.default_rng(CFG["seed"]); jobs = []
    for clip in CFG["clips"]:
        if only and clip not in only: continue
        cp = os.path.join(SRC, f"clip_{clip}.mp4"); um = os.path.join(SRC, f"unmarked_{clip}.mp4")
        if not (os.path.exists(cp) and os.path.exists(um)): raise SystemExit(f"missing {cp}/{um}: run EXP-042's run.py first")
        info = video_io.probe(cp); canvas = (info["width"], info["height"]); assert canvas[0] % 8 == 0 and canvas[1] % 8 == 0, canvas
        cid = int(rng.integers(0, 1 << 28)); seed = int(rng.integers(0, 2 ** 31)); key = f"{CFG['key_prefix']}-{clip}"
        for arm in CFG["arms"]:
            jobs.append(dict(clip=clip, clip_path=cp, unmarked=um, canvas=canvas, fps=info["fps"], arm=arm, cid=cid, seed=seed, key=key))
    return jobs


def completed(path):
    done = set()
    if os.path.exists(path):
        for l in open(path):
            if l.startswith("{"):
                r = json.loads(l)
                if r.get("kind") == "control" and r.get("control") == "wrongkey": done.add((r["source"], r["arm"]))
    return done


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=3); ap.add_argument("--only"); ap.add_argument("--skip-done", action="store_true"); ap.add_argument("--out", default="results.jsonl"); a = ap.parse_args()
    out = os.path.join(HERE, a.out); os.makedirs(WORK, exist_ok=True)
    jobs = make_jobs(a.only.split(",") if a.only else None)
    if a.skip_done:
        done = set()
        for f in os.listdir(HERE):
            if f.startswith("results") and f.endswith(".jsonl"): done |= completed(os.path.join(HERE, f))
        jobs = [j for j in jobs if (j["clip"], j["arm"]["name"]) not in done]
    print(f"{len(jobs)} jobs", flush=True)
    lab.run_jobs(jobs, job, out, a.workers, header=lab.env_header({"exp": "EXP-045", "jobs": len(jobs)}), label="chroma", mem_gb=6)
    print("done")
