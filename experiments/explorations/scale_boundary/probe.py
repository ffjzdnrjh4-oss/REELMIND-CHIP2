#!/usr/bin/env python3
"""Exploration (NOT pre-registered): why does the pilot arm fail the synthetic screen-record chain on the 1080p source `classroom` (EXP-042, 0/2 with sync found)?
Hypothesis A: the payload does not survive the 0.52x downscale of a 1920x1080 frame. Hypothesis B: the pilot sync is found but its scale/translation estimate is too imprecise.
Also two keystone (projective) warps persp1/persp3 (top edge pulled in by 1 % / 3 % of the width), which are NOT affine and hence outside the pilot model.
Probe: classroom clips embedded with pilot1.5 (alpha 8 + 12 pilots at 1.5), then plain scale s (no pad) and the full screen-record chain, CRF 23; decoded (a) with the pilot geometry
and (b) with plain rescale-to-canvas (only meaningful without pad/translation). Prints estimated A vs the true 1/s. Local, 2 clips, one run: descriptive only.
usage: python3 probe.py [--clips classroom_4,classroom_20] ; output results.json next to this file."""
import argparse, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, video_io, geometry as G
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.pipeline import decode_geometric, decode_closed_set
SRC = "/tmp/exp042"; WORK = "/tmp/probe_scale"; K = 12; AMP = 1.5
even = lambda x: int(x) // 2 * 2


def chain(name, W, H):
    if name.startswith("scale"):
        s = float(name[5:]); return f"scale={even(W * s)}:{even(H * s)}:flags=bicubic"
    if name == "screen_record":
        w2 = even(1000); h2 = even(1000 * H / W)
        return f"scale={w2}:{h2}:flags=bicubic,pad=1080:1920:40:{(1920 - h2) // 2}:black,drawbox=x=60:y={(1920 - h2) // 2 + 20}:w=120:h=60:color=white@0.85:t=fill,eq=contrast=1.05:brightness=0.02,fps=60"
    if name == "screen_record_nooverlay":
        w2 = even(1000); h2 = even(1000 * H / W); return f"scale={w2}:{h2}:flags=bicubic,pad=1080:1920:40:{(1920 - h2) // 2}:black"
    if name == "screen_record_pad_fps":
        w2 = even(1000); h2 = even(1000 * H / W); return f"scale={w2}:{h2}:flags=bicubic,pad=1080:1920:40:{(1920 - h2) // 2}:black,fps=60"
    if name.startswith("persp"):      # keystone: top edge pulled in by pct of the width (projective, NOT affine: outside what the pilots model)
        f = float(name[5:]) / 100.0
        return f"perspective=x0={W * f:.1f}:y0=0:x1={W * (1 - f):.1f}:y1=0:x2=0:y2={H}:x3={W}:y3={H}:interpolation=cubic:sense=destination"
    raise KeyError(name)


def run(clip, tmp):
    cp = os.path.join(SRC, f"clip_{clip}.mp4"); um = os.path.join(SRC, f"unmarked_{clip}.mp4")
    info = video_io.probe(cp); W, H = info["width"], info["height"]; key = f"probe-{clip}"; cid = 12345678; bits = payload.pack(cid)
    p = Params(method="ss", strength=8.0, key=key, width=W, height=H, n_pos=10, masking=True, temporal="static", fec=True, mask_floor=0.05)
    def emb(y, i):
        out = embed_frame(y, bits, p, i); return np.clip(np.rint(G.embed_pilots(out.astype(np.float32), y, key, AMP, K)), 0, 255).astype(np.uint8)
    marked = os.path.join(tmp, "m.mp4"); lab.mark_clip(cp, marked, emb, W, H, crf=18)
    ids = [cid] + [int(x) for x in np.random.default_rng(1).choice(1 << 28, size=999, replace=False) if int(x) != cid]
    rows = []
    for name in ["scale0.9", "scale0.75", "scale0.6", "scale0.52", "scale0.5", "scale0.4", "screen_record_nooverlay", "screen_record_pad_fps", "screen_record", "persp1", "persp3"]:
        tf = os.path.join(tmp, f"{name}.mp4"); lab.ffmpeg_filter(marked, tf, chain(name, W, H), crf=23)
        r = {"clip": clip, "transform": name}
        g = decode_geometric(tf, p, (W, H), ids, K, 60, 8, 1e-3, bits, "pilot", 0)
        r["geo_sync"] = g.get("sync"); r["geo_exact"] = g.get("exact"); r["geo_closed_hit"] = bool(g.get("cs_accepted") and g.get("cs_id") == cid); r["geo_A"] = g.get("A"); r["geo_t"] = g.get("t"); r["geo_inliers"] = g.get("inliers"); r["geo_mean_abs_z"] = g.get("mean_abs_z"); r["geo_sigma_null"] = g.get("sigma_null"); r["geo_cs_score"] = g.get("cs_score"); r["geo_cs_threshold"] = g.get("cs_threshold")
        if name.startswith("scale"):
            s = float(name[5:]); w2 = even(W * s); r["true_inv_scale_x"] = W / w2; r["true_inv_scale_y"] = H / even(H * s)
            c = decode_closed_set(tf, p, (W, H), ids, 8)
            r["plain_closed_hit"] = bool(c["accepted"] and c["id"] == cid); r["plain_score"] = c["score"]; r["plain_threshold"] = c["threshold"]
        rows.append(r); print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k not in ("geo_t",)}), flush=True)
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--clips", default="classroom_4,classroom_20"); a = ap.parse_args(); allr = []
    for clip in a.clips.split(","):
        tmp = os.path.join(WORK, clip); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp); allr += run(clip, tmp); shutil.rmtree(tmp, ignore_errors=True)
    json.dump(allr, open(os.path.join(HERE, "results.json"), "w"), indent=1)
