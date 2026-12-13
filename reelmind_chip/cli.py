"""Command line: python -m reelmind_chip {embed,detect,preflight} ...
Operating defaults = the measured candidate (SS, FEC, alpha 8). Defaults are NOT a platform claim: see docs/VALIDATION_REPORT.md
and experiments/*/REPORT.md for what was and was not tested."""
import argparse, json, os, sys, tempfile
import numpy as np
from . import payload, video_io, transforms, fec
from .spec import Params
from .embedder import embed_frame
from .pipeline import decode_file, decode_geometric, decode_closed_set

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


AUDIO_FS = 48000


AUTO_AUDIO_MARGIN_DB = 4.0     # EXP-040 pre-registered margin above the lowest level at which every panel codec decodes
AUTO_AUDIO_MIN_DB = -48.0      # POST-HOC floor (EXP-040/posthoc_floor.py: +3 of 91 held-out cells, mean level +2.8 dB); not validated on fresh data
AUTO_AUDIO_EXCERPT_S = 14.0    # EXP-040 tuned on 14-s excerpts


def _auto_audio_level(raw, key, content_id, min_db=AUTO_AUDIO_MIN_DB, margin_db=AUTO_AUDIO_MARGIN_DB):
    """EXP-040 closed-loop level choice on (up to) the first 14 s of the (channel-mixed) audio: lowest level at which AAC 64/32 and MP3 64
    all decode the exact id, plus `margin_db`, floored at `min_db`. Returns (level_db, info). A host for which no level up to -20 dB passes
    is UNSUITABLE (e.g. very noisy or very dynamic audio) and the audio channel is refused instead of marked at an arbitrary level."""
    from . import audio_v2
    mono = raw.mean(axis=1) if raw.ndim == 2 else raw
    seg = mono[: int(AUTO_AUDIO_EXCERPT_S * AUDIO_FS)].astype("float64")
    need = audio_v2.layout_len(AUDIO_FS, 0.09)[1]
    if len(seg) < need:
        raise SystemExit(f"--audio-db auto needs >= {need / AUDIO_FS:.1f} s of audio, found {len(seg) / AUDIO_FS:.1f} s")
    r = audio_v2.autotune_level(seg, AUDIO_FS, payload.pack(content_id), key, margin_db=margin_db)
    if not r["suitable"]:
        raise SystemExit("--audio-db auto: this audio is UNSUITABLE (no level up to -20 dB survived the codec panel); not marking the audio channel. "
                         "Embed video-only, or choose a fixed --audio-db at your own risk (audibility is untested).")
    return float(max(r["level"], min_db)), {"lowest_passing_db": r["found"], "margin_db": margin_db, "floor_db": min_db}


def _mux_marked_audio(video_only, src, dst, key, content_id, audio_db, start, duration):
    """Mark the audio of src (every channel, same PN; EXP-023/025/034) and mux it with the already marked video. The 10.4 s layout is repeated as
    many times as fits (up to 4); the v2 detector combines the copies."""
    import numpy as np
    from . import audio_v2, signature
    probe = video_io.probe(src)["audio"]
    ch = max(1, min(2, int(probe["channels"])))
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin"] + (["-ss", str(start)] if start is not None else []) + ["-i", src] + (["-t", str(duration)] if duration is not None else []) + ["-vn", "-ac", str(ch), "-ar", str(AUDIO_FS), "-f", "f32le", "-"]
    import subprocess
    raw = np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, dtype="<f4").reshape(-1, ch)
    bits = payload.pack(content_id)
    auto_info = None
    if audio_db == "auto":
        audio_db, auto_info = _auto_audio_level(raw, key, content_id)
    reps = max(1, audio_v2.max_repeats(raw.shape[0], AUDIO_FS))
    marked = np.stack([audio_v2.embed(raw[:, c], AUDIO_FS, bits, key, audio_db, repeats=reps) for c in range(ch)], axis=1)
    marked = np.clip(marked, -1.0, 1.0).astype("<f4")                  # clip once, at export
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", video_only, "-f", "f32le", "-ar", str(AUDIO_FS), "-ac", str(ch), "-i", "-",
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", dst], input=marked.tobytes(), check=True)
    return audio_db, auto_info


def _embed_luma(y, i, bits, p, key, pilots, pilot_k):
    out = embed_frame(y, bits, p, i)
    if pilots > 0:                                           # EXP-033/037: geometry pilots; NOTE their visibility/size cost
        from . import geometry
        out = np.clip(np.rint(geometry.embed_pilots(out.astype(np.float32), y, key, pilots, pilot_k)), 0, 255).astype(np.uint8)
    return out


def _default_workers():
    """Frame-level worker threads for the encoder (frames are independent; numpy releases the GIL). REELMIND_WORKERS overrides; 1 = serial."""
    env = os.environ.get("REELMIND_WORKERS")
    if env:
        try:
            return max(1, int(env))
        except ValueError:
            raise SystemExit(f"REELMIND_WORKERS must be an integer, got {env!r}")
    return max(1, min(4, os.cpu_count() or 1))


def _ordered_map(fn, items, workers=None):
    """Like map(), but runs fn on up to `workers` threads while keeping the ORDER of the results and bounding the number of frames in flight
    (memory stays O(workers) frames). workers=1 runs serially in the calling thread. Results are identical to the serial map."""
    workers = _default_workers() if workers is None else max(1, int(workers))
    if workers == 1:
        for it in items:
            yield fn(it)
        return
    from collections import deque
    from concurrent.futures import ThreadPoolExecutor
    window = workers * 2
    with ThreadPoolExecutor(max_workers=workers) as ex:
        pending = deque()
        try:
            for it in items:
                pending.append(ex.submit(fn, it))
                if len(pending) >= window:
                    yield pending.popleft().result()
            while pending:
                yield pending.popleft().result()
        finally:
            for f in pending:
                f.cancel()


def embed(src, dst, key, content_id, strength, floor, start=None, duration=None, crf=18, n_pos=10, band="mid", audio_db=None, pilots=0.0, pilot_k=12, workers=None):
    info = video_io.probe(src)
    p = _params(info, key, strength, floor, n_pos, band)
    bits = payload.pack(content_id)
    def _one(item):
        i, (y, u, v) = item
        return _embed_luma(y, i, bits, p, key, pilots, pilot_k), u, v
    frames = _ordered_map(_one, enumerate(video_io.read_frames(src, start, duration)), workers)
    if audio_db is not None:
        if not info["audio"]:
            raise SystemExit("--audio-db needs a source with an audio stream")
        with tempfile.TemporaryDirectory() as d:
            vo = os.path.join(d, "v.mp4")
            video_io.write_video(frames, vo, info["width"], info["height"], info["fps"], crf=crf)
            used_db, auto_info = _mux_marked_audio(vo, src, dst, key, content_id, audio_db if audio_db == "auto" else float(audio_db), start, duration)
        res = {"out": dst, "params": p.tag(), "content_id": content_id, "audio_db": float(used_db), "pilots": float(pilots)}
        if auto_info is not None:
            res["audio_autotune"] = auto_info
        return res
    video_io.write_video(frames, dst, info["width"], info["height"], info["fps"], crf=crf, audio_src=src if info["audio"] else None,
                         audio_start=start, audio_dur=duration)
    return {"out": dst, "params": p.tag(), "content_id": content_id, "pilots": float(pilots)}


def detect_audio(path, key, rate_scan=False):
    """Blind audio-channel detection with the v2 detector (whitened matched filter, non-coherent whole-layout sync, copy combining; EXP-034/036).
    Needs >= 10.4 s of audio; stereo is mixed to mono. Decodes v1- and v2-embedded files alike (the embedding is identical).
    rate_scan=True: if the ordinary decode finds nothing, search a time-scale error of the received audio, |eps| <= 1.5e-3 (plain resampling), jointly with the
    start lag (audio_rate.py, EXP-047). Acceptance by either route is a decision from two CRC tests; the result reports `route` and the estimated `eps`."""
    from . import audio_v2, signature
    x = signature.audio_pcm(path, sr=AUDIO_FS).astype("float32")
    if len(x) < audio_v2.layout_len(AUDIO_FS, 0.09)[1]:
        return {"detected": False, "reason": "audio missing or shorter than the 10.4 s the payload needs"}
    z, lag, _ = audio_v2.symbol_stats(x, AUDIO_FS, key, 0.0, True)
    res = {"detected": False, "reason": "no synchronisation candidate", "route": "plain"}
    if z is not None:
        _, ok, cid = audio_v2.decode_z(z)
        res = {"detected": bool(ok), "content_id": int(cid) if ok else None, "mean_abs_z": round(float(np.mean(np.abs(z))), 2), "lag_samples": int(lag), "route": "plain"}
    if rate_scan and not res["detected"]:
        from . import audio_rate
        zr, lr, eps, _ = audio_rate.symbol_stats_rate(x.astype("float64"), AUDIO_FS, key)
        if zr is not None:
            _, ok, cid = audio_v2.decode_z(zr)
            if ok:
                return {"detected": True, "content_id": int(cid), "mean_abs_z": round(float(np.mean(np.abs(zr))), 2), "lag_samples": int(lr), "eps": float(eps), "route": "rate-scan"}
    return res


def _read_ids(path):
    """--ids FILE: one content id per line (first token; '#' lines are comments). A clear one-line error instead of a traceback for a missing or malformed file."""
    try:
        with open(path, encoding="utf-8") as f:
            ids = [int(l.split()[0]) for l in f if l.strip() and not l.lstrip().startswith("#")]
    except OSError as e:
        raise SystemExit(f"--ids: cannot read the id list {path!r}: {e.strerror or e} (it must be a FILE with one content id per line, not a comma list)")
    except ValueError:
        raise SystemExit(f"--ids: {path!r} must contain one integer content id per line")
    if not ids:
        raise SystemExit("--ids file is empty")
    return ids


def detect(path, key, strength, floor, canvas=None, n_pos=10, band="mid", align=False, geometry=False, ids=None, pilot_k=12, sync_frames=200, plain_fallback=True, dihedral=False):
    """align=True: search the block-grid phase/shift (crop or pad up to ~23 px at top/left; EXP-012) before the single CRC decision.
    geometry=True: blind pilot-constellation synchronisation (needs a file embedded with --pilots; EXP-033). ids: closed-set identification among
    a known id list with a per-file calibrated null (EXP-030/031); the result then also reports `closed_set`.
    dihedral=True: if nothing was decoded, also try the 8 flips / 90-degree rotations without pilots (pipeline.decode_dihedral, EXP-050); the result then
    reports `route` "dihedral:<op>"; an acceptance by any route is a decision from several tests (closed-set alpha is Bonferroni-corrected within the dihedral
    route; the blind CRC rate grows with the number of routes)."""
    if dihedral:
        res = detect(path, key, strength, floor, canvas, n_pos, band, align, geometry, ids, pilot_k, sync_frames, plain_fallback, False)
        if res.get("detected") or res.get("closed_set", {}).get("accepted"):
            return res
        from .pipeline import decode_dihedral
        info_ = video_io.probe(path); cv = canvas or (info_["width"], info_["height"])
        pp = Params(method="ss", strength=float(strength), key=key, width=cv[0], height=cv[1], n_pos=int(n_pos), band=band, masking=True, temporal="static", fec=True, mask_floor=float(floor))
        rd = decode_dihedral(path, pp, cv, ids)
        ok = bool(rd.get("cs_accepted")) if ids is not None else bool(rd.get("detected"))
        if ok:
            out = {"detected": bool(rd.get("detected")), "content_id": rd.get("content_id"), "mean_abs_z": rd.get("mean_abs_z"), "route": f"dihedral:{rd['op']}", "ops_tested": rd["ops_tested"]}
            if ids is not None:
                out["closed_set"] = {"id": rd["cs_id"], "accepted": True, "score": round(rd["cs_score"], 1), "threshold": round(rd["cs_threshold"], 1)}
            return out
        res["dihedral_ops_tested"] = rd.get("ops_tested", 0)
        return res
    info = video_io.probe(path)
    if align and canvas is None:
        raise SystemExit("--align needs --canvas WxH (the ORIGINALLY marked canvas): the key-derived layout depends on it")
    canvas = canvas or (info["width"], info["height"])
    p = Params(method="ss", strength=float(strength), key=key, width=canvas[0], height=canvas[1], n_pos=int(n_pos), band=band, masking=True, temporal="static", fec=True, mask_floor=float(floor))
    if geometry:
        r = decode_geometric(path, p, canvas, ids, pilot_k, int(sync_frames), 8, 1e-3, None, "pilot", 0)
        res = {"sync": r["sync"], "detected": bool(r.get("detected", False)), "content_id": r.get("content_id"), "mean_abs_z": r.get("mean_abs_z")}
        if "A" in r:
            res["A"], res["t"] = r["A"], r["t"]
        if ids is not None and r["sync"]:
            res["closed_set"] = {"id": r["cs_id"], "accepted": bool(r["cs_accepted"]), "score": round(r["cs_score"], 1), "threshold": round(r["cs_threshold"], 1)}
        res["route"] = "pilot"
        if plain_fallback and not (res["detected"] or res.get("closed_set", {}).get("accepted")):
            # Fallback (exploration scale_boundary): pilots can fail to sync on a file that the ordinary rescale-to-canvas decode still reads (e.g. a pure
            # 0.4x downscale puts the upper pilots beyond Nyquist, plain decode 2/2). Try the ordinary route; an acceptance by EITHER route is a
            # decision from two tests (blind CRC acceptance roughly doubles; the closed-set alpha is applied per route).
            plain = detect(path, key, strength, floor, canvas, n_pos, band, align, False, ids, pilot_k, sync_frames)
            if plain.get("detected") or plain.get("closed_set", {}).get("accepted"):
                plain["route"] = "plain-fallback"; plain["sync"] = res["sync"]
                return plain
        return res
    if ids is not None:
        r = decode_closed_set(path, p, canvas, ids, 8, 1e-3, 0)
        b = r["blind"]                      # same detector as the ordinary blind pass: no second read of the file
        d0 = {"detected": b["detected"], "content_id": b["content_id"], "mean_abs_z": round(b["mean_abs_z"], 2), "frames": b["frames"]}
        d0["closed_set"] = {"id": r["id"], "accepted": bool(r["accepted"]), "score": round(r["score"], 1), "threshold": round(r["threshold"], 1), "sigma_null": round(r["sigma_null"], 2)}
        return d0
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


def detect_joint(path, key, strength, floor, canvas=None, n_pos=10, band="mid", ids=None, n_decoy=8):
    """Joint audio+video soft-decision decoding (fusion.py; EXP-039). Both channels carry the same FEC codeword; their per-symbol statistics are
    combined with weights mu/sigma^2 (sigma = per-file null scale from decoy keys), so two channels that are each too weak to decode alone can
    still decode together, and a channel without a marker gets weight ~0. The joint decision is ONE CRC test (not three). Lab decoding aid only."""
    from . import audio_v2, fusion, signature, closed_set as cs
    info = video_io.probe(path)
    canvas = canvas or (info["width"], info["height"])
    p = Params(method="ss", strength=float(strength), key=key, width=canvas[0], height=canvas[1], n_pos=int(n_pos), band=band, masking=True, temporal="static", fec=True, mask_floor=float(floor))
    rv = decode_closed_set(path, p, canvas, ids or [0], n_decoy, 1e-3, 0, return_decoy_z=False)
    zv, sv = np.asarray(rv["z"], dtype=np.float64), float(rv["sigma_null"])
    za, sa, alag = None, 1.0, None
    if info["audio"]:
        x = signature.audio_pcm(path, sr=AUDIO_FS).astype("float32")
        if len(x) >= audio_v2.layout_len(AUDIO_FS, 0.09)[1]:
            z, alag, _ = audio_v2.symbol_stats(x, AUDIO_FS, key, 0.0, True)
            if z is not None:                                  # selection-matched null (EXP-039): decoy keys run their OWN sync search
                za, sa = np.asarray(z, dtype=np.float64), cs.calibrated_sigma(audio_v2.null_z(x, AUDIO_FS, key, 4))
    bits, ok, cid, ws = fusion.decode_blind([zv, za], [sv, sa])
    res = {"joint": {"detected": bool(ok), "content_id": int(cid) if ok else None, "weights": {"video": round(ws[0], 3), "audio": round(ws[1], 3)}},
           "video": {"detected": bool(payload.unpack(fec.decode_soft(-zv))["crc_ok"]), "sigma_null": round(sv, 2)},
           "audio": {"present": za is not None, "sigma_null": round(sa, 2), "lag_samples": None if alag is None else int(alag)}}
    if za is not None:
        u = payload.unpack(fec.decode_soft(-za)); res["audio"]["detected"] = bool(u["crc_ok"])
    if ids is not None:
        r = fusion.identify([zv, za], [sv, sa], cs.codebook(ids), ids)
        res["joint"]["closed_set"] = {"id": r["id"], "accepted": bool(r["accepted"]), "score": round(r["score"], 1), "threshold": round(r["threshold"], 1)}
    return res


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


def _audio_db_arg(v):
    if str(v).lower() == "auto":
        return "auto"
    try:
        return float(v)
    except ValueError:
        raise argparse.ArgumentTypeError("--audio-db takes a number (dB) or 'auto'")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    if argv and argv[0] == "profile":                  # REELMIND PROFILE COMPILER (profile_compiler.py): its own option set, `profile --help` lists it
        from . import profile_compiler
        return profile_compiler.main(argv[1:])
    ap = argparse.ArgumentParser(prog="reelmind_chip", epilog="also: `profile --video V --profile P --out DIR` - the profile compiler (see docs/PROFILE_COMPILER.md)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("embed", "detect", "preflight", "autotune"):
        s = sub.add_parser(name)
        s.add_argument("input")
        if name == "embed":
            s.add_argument("output"); s.add_argument("--id", type=int, required=True)
            s.add_argument("--start", type=float); s.add_argument("--duration", type=float)
            s.add_argument("--audio-db", type=_audio_db_arg, help="also mark the audio channel at this strength in dB relative to the local RMS, or 'auto' (EXP-040: closed-loop search on the first 14 s: lowest level at which AAC64/AAC32/MP3-64 all decode, +4 dB margin, floored at -48 dB [post-hoc floor]; held-out recovery 94.5%% over 13 hosts x 7 transforms vs 75.8%% for fixed -44 dB; noise-like hosts get louder levels, refused when UNSUITABLE). Fixed values: EXP-034/036 (-32 dB decoded 91%% of codec cells over 7 sources, -26 dB 100%%). Needs >= 10.4 s of audio; repeated up to 4x when longer; audibility UNTESTED on humans)")
            s.add_argument("--pilots", type=float, default=0.0, help="amplitude (luma levels) of the geometry pilots (0 = off; pilots cost visibility proxy and file size, so they are opt-in). Measured configuration (K12, --pilot-k 12; local lab, generic ffmpeg edits, proxies unvalidated): 0.6 for 3-s clips (EXP-043/046: core closed-set 93-94%%, Watson D +23%%, size +5%%) and 0.45 for clips of 8 s or more with --sync-frames 200 (EXP-048: core 39/40 on 5 clips, D +12%%, size +4%%); 1.0 is the robust option (EXP-046: core 98%%, D +59%%, size +13%%). Hard combinations (mirror + 0.75x downscale + CRF33, 1080p screen-record at 0.52x) can still fail. See docs/MARKER_SPECIFICATION.md Revision 5")
            s.add_argument("--pilot-k", type=int, default=12, help="number of pilots (embed and detect must agree)")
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
            s.add_argument("--audio", action="store_true", help="also run the audio-channel detector")
            s.add_argument("--audio-rate-scan", action="store_true", help="with --audio: if the ordinary audio decode finds nothing, also search a time-scale error of the received audio, |eps| <= 0.15%% (plain resampling only; EXP-047: 209/252 vs 0/252 retimed cells, ~1.7x decode time; one layout copy and a +-2 s start window only; no help against pitch-preserving tempo editors or larger speed changes). Acceptance by either route is two CRC tests")
            s.add_argument("--joint", action="store_true", help="joint audio+video soft-decision decoding (EXP-039); reports single-channel and joint results; with --ids also a joint closed-set decision")
            s.add_argument("--align", action="store_true", help="search crop/pad offsets before decoding (about 20 s per 720p file)")
            s.add_argument("--canvas", help="WxH of the originally marked canvas (default: the file's own size)")
            s.add_argument("--geometry", action="store_true", help="blind pilot-constellation geometry sync (file must have been embedded with --pilots); needs --canvas of the originally marked size when the file was rescaled. If the pilot route does not decode, the ordinary rescale-to-canvas route is tried too (result field `route`)")
            s.add_argument("--ids", help="text file with one candidate content id per line: closed-set identification with a per-file calibrated false-alarm control (EXP-030/031)")
            s.add_argument("--pilot-k", type=int, default=12, help="number of pilots used at embedding")
            s.add_argument("--dihedral", action="store_true", help="if nothing was decoded, also try the 8 flips / 90-degree rotations WITHOUT pilots (EXP-050: recovers a mirrored + downscaled + CRF-33 file that the pilot route misses). Costs up to 2 extra decode passes; each extra route adds to the false-acceptance rate (closed-set alpha is Bonferroni-corrected within the route)")
            s.add_argument("--no-plain-fallback", action="store_true", help="with --geometry: do not try the ordinary rescale-to-canvas route when the pilot route does not decode (saves one decode pass on files that carry no readable marker)")
            s.add_argument("--sync-frames", type=int, default=200, help="frames (spread evenly over the clip) averaged for the pilot sync; clips with fewer frames use all. Default 200 since EXP-048 (8-s clips: 60 -> 200 recovered +6 cells over three amplitudes, pre-registered threshold met exactly at +6; NOT measured on 3-s clips, where 200 means all ~90 frames). EXP-037/043/046 used 60, EXP-033/042 used 30")
    a = ap.parse_args(argv)
    if a.cmd == "detect" and a.audio_rate_scan and not a.audio:
        ap.error("--audio-rate-scan needs --audio")
    if a.cmd == "detect" and a.dihedral and (a.joint or a.align):
        ap.error("--dihedral works with the plain and --geometry routes only (not with --joint or --align)")
    a.key = resolve_key(a.key, a.key_file)
    if a.cmd == "embed":
        res = embed(a.input, a.output, a.key, a.id, a.strength, a.floor, a.start, a.duration, n_pos=a.n_pos, band=a.band, audio_db=a.audio_db, pilots=a.pilots, pilot_k=a.pilot_k)
    elif a.cmd == "detect":
        if a.joint:
            res = detect_joint(a.input, a.key, a.strength, a.floor, _parse_canvas(a.canvas) if a.canvas else None, a.n_pos, a.band, _read_ids(a.ids) if a.ids else None)
            print(json.dumps(res, indent=1)); return
        res = detect(a.input, a.key, a.strength, a.floor, _parse_canvas(a.canvas) if a.canvas else None, a.n_pos, a.band, a.align, a.geometry, _read_ids(a.ids) if a.ids else None, a.pilot_k, a.sync_frames, not a.no_plain_fallback, a.dihedral)
        if a.audio:
            res = {"video": res, "audio": detect_audio(a.input, a.key, a.audio_rate_scan)}
    elif a.cmd == "autotune":
        from . import tune
        bad = [t for t in a.profiles if t not in transforms.CATALOG]
        if bad:
            raise SystemExit(f"unknown profile(s): {bad}; known: {sorted(transforms.CATALOG)}")
        res = tune.autotune(a.input, a.key, a.start, a.duration, tune.LADDER_LONG if a.long else tune.LADDER, tuple(a.profiles), a.margin, a.n_pos, a.band)
    else:
        res = preflight(a.input, a.key, a.strength, a.floor, a.start, a.duration, n_pos=a.n_pos, band=a.band)
    print(json.dumps(res, indent=1))


def run(argv=None):
    """Entry point used by `python -m reelmind_chip`: unusable input is reported in one line with exit code 2 instead of a traceback."""
    try:
        return main(argv)
    except video_io.VideoError as e:
        print(f"reelmind_chip: error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(run())
