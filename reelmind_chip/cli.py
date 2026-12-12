"""Command line: python -m reelmind_chip {embed,detect,preflight} ...
Operating defaults = the measured candidate (SS, FEC, alpha 8). Defaults are NOT a platform claim: see docs/VALIDATION_REPORT.md
and experiments/*/REPORT.md for what was and was not tested."""
import argparse, json, os, sys, tempfile
import numpy as np
from . import payload, video_io, transforms
from .spec import Params
from .embedder import embed_frame
from .pipeline import decode_file

DEFAULT = dict(strength=8.0, floor=0.05)
PREFLIGHT_PROFILES = ("x264_crf33", "scale75_crf28", "x264_crf36")


def _params(info, key, strength, floor):
    w, h = info["width"], info["height"]
    if w % 8 or h % 8:
        raise SystemExit(f"frame size {w}x{h} must be a multiple of 8 in both dimensions (re-export the video first)")
    return Params(method="ss", strength=float(strength), key=key, width=w, height=h, n_pos=10, masking=True, temporal="static", fec=True, mask_floor=float(floor))


def embed(src, dst, key, content_id, strength, floor, start=None, duration=None, crf=18):
    info = video_io.probe(src)
    p = _params(info, key, strength, floor)
    bits = payload.pack(content_id)
    frames = ((embed_frame(y, bits, p, i), u, v) for i, (y, u, v) in enumerate(video_io.read_frames(src, start, duration)))
    video_io.write_video(frames, dst, info["width"], info["height"], info["fps"], crf=crf, audio_src=src if info["audio"] else None,
                         audio_start=start, audio_dur=duration)
    return {"out": dst, "params": p.tag(), "content_id": content_id}


def detect(path, key, strength, floor, canvas=None):
    info = video_io.probe(path)
    canvas = canvas or (info["width"], info["height"])
    p = Params(method="ss", strength=float(strength), key=key, width=canvas[0], height=canvas[1], n_pos=10, masking=True, temporal="static", fec=True, mask_floor=float(floor))
    from .detector import Detector
    d = Detector(p)
    for i, (y, _, _) in enumerate(video_io.read_frames(path, scale_to=None if (info["width"], info["height"]) == canvas else canvas)):
        d.update(y, i)
    res = d.result()
    return {"detected": res.detected, "content_id": int(res.content_id) if res.detected else None, "mean_abs_z": round(res.mean_abs_z, 2), "frames": res.n_frames}


def preflight(src, key, strength, floor, start=0.0, duration=3.0, profiles=PREFLIGHT_PROFILES):
    """Embed a short excerpt of YOUR video, push it through generic re-encodes and report exact recovery. Local lab result for this
    excerpt only; it predicts nothing about a platform."""
    info = video_io.probe(src)
    canvas = (info["width"], info["height"])
    out = {}
    with tempfile.TemporaryDirectory() as d:
        marked = os.path.join(d, "m.mp4")
        cid = 123456
        embed(src, marked, key, cid, strength, floor, start, duration)
        p = _params(info, key, strength, floor)
        bits = payload.pack(cid)
        for tn in profiles:
            tf = os.path.join(d, tn + ".mp4")
            transforms.apply(transforms.CATALOG[tn], marked, tf)
            r = decode_file(tf, [("k", p, "none")], canvas, bits)["k"]
            out[tn] = {"exact": r["exact"], "ber": round(r["ber"], 3), "mean_abs_z": r["mean_abs_z"]}
    out["all_exact"] = all(v["exact"] for k, v in out.items() if isinstance(v, dict))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="reelmind_chip")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("embed", "detect", "preflight"):
        s = sub.add_parser(name)
        s.add_argument("input")
        if name == "embed":
            s.add_argument("output"); s.add_argument("--id", type=int, required=True)
            s.add_argument("--start", type=float); s.add_argument("--duration", type=float)
        if name == "preflight":
            s.add_argument("--start", type=float, default=0.0); s.add_argument("--duration", type=float, default=3.0)
        s.add_argument("--key", required=True, help="secret string; never commit it")
        s.add_argument("--strength", type=float, default=DEFAULT["strength"]); s.add_argument("--floor", type=float, default=DEFAULT["floor"])
        if name == "detect":
            s.add_argument("--canvas", help="WxH of the originally marked canvas (default: the file's own size)")
    a = ap.parse_args(argv)
    if a.cmd == "embed":
        res = embed(a.input, a.output, a.key, a.id, a.strength, a.floor, a.start, a.duration)
    elif a.cmd == "detect":
        res = detect(a.input, a.key, a.strength, a.floor, tuple(int(x) for x in a.canvas.split("x")) if a.canvas else None)
    else:
        res = preflight(a.input, a.key, a.strength, a.floor, a.start, a.duration)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
