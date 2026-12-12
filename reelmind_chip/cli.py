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


def resolve_key(args_key=None, key_file=None, env=os.environ):
    """Key sources, in order: --key-file (first line), REELMIND_KEY environment variable, --key.
    A key on the command line is visible in process listings and shell history; prefer the file or the environment."""
    if key_file:
        with open(key_file, encoding="utf-8") as f:
            k = f.readline().rstrip("\r\n")
    else:
        k = env.get("REELMIND_KEY") or args_key
    if not k:
        raise SystemExit("no key: use --key-file PATH, the REELMIND_KEY environment variable, or --key")
    return k


def _parse_canvas(txt):
    try:
        w, h = (int(x) for x in txt.lower().split("x"))
    except ValueError:
        raise SystemExit("--canvas must look like 1080x1920")
    if w <= 0 or h <= 0 or w % 8 or h % 8:
        raise SystemExit("--canvas dimensions must be positive multiples of 8")
    return (w, h)


def _params(info, key, strength, floor, n_pos=10, band="mid"):
    w, h = info["width"], info["height"]
    if w % 8 or h % 8:
        raise SystemExit(f"frame size {w}x{h} must be a multiple of 8 in both dimensions (re-export the video first)")
    return Params(method="ss", strength=float(strength), key=key, width=w, height=h, n_pos=int(n_pos), band=band, masking=True, temporal="static", fec=True, mask_floor=float(floor))


def embed(src, dst, key, content_id, strength, floor, start=None, duration=None, crf=18, n_pos=10, band="mid"):
    info = video_io.probe(src)
    p = _params(info, key, strength, floor, n_pos, band)
    bits = payload.pack(content_id)
    frames = ((embed_frame(y, bits, p, i), u, v) for i, (y, u, v) in enumerate(video_io.read_frames(src, start, duration)))
    video_io.write_video(frames, dst, info["width"], info["height"], info["fps"], crf=crf, audio_src=src if info["audio"] else None,
                         audio_start=start, audio_dur=duration)
    return {"out": dst, "params": p.tag(), "content_id": content_id}


def detect(path, key, strength, floor, canvas=None, n_pos=10, band="mid", align=False):
    """align=True: search the block-grid phase/shift (crop or pad up to ~23 px at top/left; EXP-012) before the single CRC decision."""
    info = video_io.probe(path)
    if align and canvas is None:
        raise SystemExit("--align needs --canvas WxH (the ORIGINALLY marked canvas): the key-derived layout depends on it")
    canvas = canvas or (info["width"], info["height"])
    p = Params(method="ss", strength=float(strength), key=key, width=canvas[0], height=canvas[1], n_pos=int(n_pos), band=band, masking=True, temporal="static", fec=True, mask_floor=float(floor))
    if align:
        from .pipeline import decode_aligned
        r = decode_aligned(path, p)         # no rescale: crop/pad only; the file keeps its own size
        return {"detected": r["detected"], "mean_abs_z": r["mean_abs_z"], "phase": list(r["phase"]), "shift": list(r["shift"])}
    from .detector import Detector
    d = Detector(p)
    for i, (y, _, _) in enumerate(video_io.read_frames(path, scale_to=None if (info["width"], info["height"]) == canvas else canvas)):
        d.update(y, i)
    res = d.result()
    return {"detected": res.detected, "content_id": int(res.content_id) if res.detected else None, "mean_abs_z": round(res.mean_abs_z, 2), "frames": res.n_frames}


def preflight(src, key, strength, floor, start=0.0, duration=3.0, profiles=PREFLIGHT_PROFILES, n_pos=10, band="mid"):
    """Embed a short excerpt of YOUR video, push it through generic re-encodes and report exact recovery. Local lab result for this
    excerpt only; it predicts nothing about a platform."""
    info = video_io.probe(src)
    canvas = (info["width"], info["height"])
    out = {}
    with tempfile.TemporaryDirectory() as d:
        marked = os.path.join(d, "m.mp4")
        cid = 123456
        embed(src, marked, key, cid, strength, floor, start, duration, n_pos=n_pos, band=band)
        p = _params(info, key, strength, floor, n_pos, band)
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
    for name in ("embed", "detect", "preflight", "autotune"):
        s = sub.add_parser(name)
        s.add_argument("input")
        if name == "embed":
            s.add_argument("output"); s.add_argument("--id", type=int, required=True)
            s.add_argument("--start", type=float); s.add_argument("--duration", type=float)
        if name in ("preflight", "autotune"):
            s.add_argument("--start", type=float, default=0.0); s.add_argument("--duration", type=float, default=3.0)
        if name == "autotune":
            s.add_argument("--long", action="store_true", help="use the 12-s-clip ladder (alpha from 4) instead of the 3-s ladder (alpha from 6)")
            s.add_argument("--margin", type=int, default=0, help="extra ladder rungs above the first passing one (EXP-011/015: 0 was enough; EXP-002: minimal passing settings can fail other segments)")
            s.add_argument("--profiles", nargs="+", default=list(PREFLIGHT_PROFILES), help="transforms the chosen setting must survive; it is protected only up to the harshest one listed")
        s.add_argument("--key", help="secret string (visible in process list; prefer --key-file or REELMIND_KEY); never commit it")
        s.add_argument("--n-pos", type=int, default=10, help="DCT positions per block (EXP-017/019: 2-3 survive starved delivery better at equal proxy visibility; use the same value for embed and detect: a mismatch dilutes the detection statistic)")
        s.add_argument("--band", default="mid", choices=("mid", "low", "vlow"))
        s.add_argument("--key-file", help="file whose first line is the secret key (keep it outside the repository)")
        if name != "autotune":
            s.add_argument("--strength", type=float, default=DEFAULT["strength"]); s.add_argument("--floor", type=float, default=DEFAULT["floor"])
        if name == "detect":
            s.add_argument("--align", action="store_true", help="search crop/pad offsets before decoding (about 20 s per 720p file)")
            s.add_argument("--canvas", help="WxH of the originally marked canvas (default: the file's own size)")
    a = ap.parse_args(argv)
    a.key = resolve_key(a.key, a.key_file)
    if a.cmd == "embed":
        res = embed(a.input, a.output, a.key, a.id, a.strength, a.floor, a.start, a.duration, n_pos=a.n_pos, band=a.band)
    elif a.cmd == "detect":
        res = detect(a.input, a.key, a.strength, a.floor, _parse_canvas(a.canvas) if a.canvas else None, a.n_pos, a.band, a.align)
    elif a.cmd == "autotune":
        from . import tune
        bad = [t for t in a.profiles if t not in transforms.CATALOG]
        if bad:
            raise SystemExit(f"unknown profile(s): {bad}; known: {sorted(transforms.CATALOG)}")
        res = tune.autotune(a.input, a.key, a.start, a.duration, tune.LADDER_LONG if a.long else tune.LADDER, tuple(a.profiles), a.margin, a.n_pos, a.band)
    else:
        res = preflight(a.input, a.key, a.strength, a.floor, a.start, a.duration, n_pos=a.n_pos, band=a.band)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
