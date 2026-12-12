"""Lab harness shared by the experiments EXP-029 and later: a multi-source corpus, clip preparation, marking, transforms,
decoding, objective quality and a parallel job runner. Corpus media live OUTSIDE the repository (REELMIND_CORPUS_DIR, default
/tmp/corpus); `experiments/corpus/MANIFEST.json` records provenance. Nothing here talks to any platform."""
import json, os, shutil, subprocess, sys, time
from multiprocessing import Pool
import numpy as np
from . import video_io

CORPUS_DIR = os.environ.get("REELMIND_CORPUS_DIR", "/tmp/corpus")
FF = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]


def corpus_path(name):
    p = os.path.join(CORPUS_DIR, f"{name}.mp4")
    if not os.path.exists(p):
        raise FileNotFoundError(f"corpus source {name!r} not found at {p}; see experiments/corpus/MANIFEST.json")
    return p


def corpus_info(name):
    return video_io.probe(corpus_path(name))


def native_canvas(name):
    i = corpus_info(name)
    return (i["width"] // 8 * 8, i["height"] // 8 * 8)


def make_clip(name, start, dur, out, canvas=None, fps=None, crop_to_canvas=True):
    """Cut [start, start+dur) of a corpus source into a near-lossless H.264 'unmarked source' of exactly `canvas` luma size
    (default: the native size rounded down to multiples of 8, by cropping - never by resampling)."""
    info = corpus_info(name)
    W, H = canvas or native_canvas(name)
    vf = []
    if (W, H) != (info["width"], info["height"]):
        if canvas is None or (W <= info["width"] and H <= info["height"] and crop_to_canvas):
            vf.append(f"crop={W}:{H}")
        else:
            vf.append(f"scale={W}:{H}:flags=bicubic")
    if fps:
        vf.append(f"fps={fps}")
    # OUTPUT-side seek (-ss after -i): the decoder runs from the start of the file. Input-side seek into the 4:4:4 cockatoo source produced
    # "error while decoding MB ..." concealment glitches (EXP-029..033 cockatoo@5 and @10 were affected; see experiments/ERRATA-cockatoo-seek.md).
    cmd = FF + ["-i", corpus_path(name), "-ss", str(start), "-t", str(dur)]
    if vf:
        cmd += ["-vf", ",".join(vf)]
    cmd += ["-an", "-c:v", "libx264", "-preset", "medium", "-crf", "10", "-pix_fmt", "yuv420p", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode or "error while decoding" in r.stderr:
        raise RuntimeError(f"make_clip({name}, {start}): decode errors in the source excerpt: " + r.stderr[-300:])
    return (W, H)


def mark_clip(src, dst, embed_fn, w, h, crf=18, fps=None):
    """embed_fn(y, frame_index) -> marked luma. Chroma is untouched. Export is H.264 at `crf` (the marked 'master')."""
    info = video_io.probe(src)
    frames = video_io.read_frames(src)
    video_io.write_video(iter([(embed_fn(y, i), u, v) for i, (y, u, v) in enumerate(frames)]), dst, w, h, fps or info["fps"], crf=crf)


def ffmpeg_filter(src, dst, vf, crf=20, extra=()):
    """Apply an ffmpeg -vf chain and re-encode with H.264 CRF (a generic stand-in for user/platform re-processing)."""
    cmd = FF + ["-i", src, "-vf", vf, *extra, "-an", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", dst]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("ffmpeg_filter failed: " + r.stderr[-400:])


def _x264(crf):
    return ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", "-an"]


def _abr(kbps):
    return ["-c:v", "libx264", "-preset", "medium", "-b:v", f"{kbps}k", "-maxrate", f"{int(kbps * 1.25)}k", "-bufsize", f"{kbps * 2}k",
            "-g", "60", "-pix_fmt", "yuv420p", "-an"]


# Landscape / generic re-processing panel (name -> (vf chain or None, encoder args)). Stand-ins, NOT Instagram's pipeline.
PANEL = {
    "none": (None, ["-c", "copy"]),  # identity (added after EXP-038 raised KeyError on its pre-registered 'none' cell)
    "crf28": (None, _x264(28)), "crf33": (None, _x264(33)), "crf36": (None, _x264(36)), "crf38": (None, _x264(38)),
    "scale75_crf28": ("scale=trunc(iw*0.75/2)*2:trunc(ih*0.75/2)*2:flags=bicubic", _x264(28)),
    "fps24_crf28": ("fps=24", _x264(28)),
    "abr_x0.667_800k": ("scale=trunc(iw*2/3/2)*2:trunc(ih*2/3/2)*2:flags=bicubic", _abr(800)),
    "abr_x0.5_400k": ("scale=trunc(iw*0.5/2)*2:trunc(ih*0.5/2)*2:flags=bicubic", _abr(400)),
}


def apply_panel(name, src, dst):
    vf, enc = PANEL[name]
    cmd = FF + ["-i", src] + (["-vf", vf] if vf else []) + enc + [dst]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"panel {name} failed: " + r.stderr[-400:])


def _limit_memory(gb):
    """Pool initializer: cap each worker's address space so a runaway allocation raises MemoryError (caught by the job) instead of an
    OOM kill that silently loses the job (observed once in EXP-033: one worker reached 12 GB)."""
    import resource
    lim = int(gb * 1024 ** 3)
    resource.setrlimit(resource.RLIMIT_AS, (lim, lim))


def run_jobs(jobs, fn, out_path, workers=4, header=None, label="", mem_gb=None):
    """Run fn(job)->list[dict] over a pool; stream rows to a jsonl file. Returns all rows. mem_gb caps each worker's address space."""
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    rows, t0 = [], time.time()
    with open(out_path, "w") as f, Pool(workers, initializer=_limit_memory if mem_gb else None, initargs=(mem_gb,) if mem_gb else ()) as pool:
        if header is not None:
            f.write(json.dumps({"kind": "env", **header}) + "\n")
        for i, r in enumerate(pool.imap_unordered(fn, jobs)):
            for row in r:
                f.write(json.dumps(row, default=_js) + "\n")
                rows.append(row)
            f.flush()
            print(f"[{time.time() - t0:6.0f}s] {label} {i + 1}/{len(jobs)}", flush=True)
    return rows


def _js(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, np.bool_):
        return bool(o)
    raise TypeError(type(o))


def env_header(extra=None):
    import platform
    h = {"ffmpeg": subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0],
         "python": platform.python_version(), "numpy": np.__version__}
    h.update(extra or {})
    return h


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def load_rows(path):
    """Rows of a results.jsonl. Env var REELMIND_EXCLUDE="source:start,source:start" drops rows of those clips (used to re-analyse without the
    clips found to be corrupted by input-side seeking, experiments/ERRATA-cockatoo-seek.md)."""
    ex = {tuple(x.split(":")) for x in os.environ.get("REELMIND_EXCLUDE", "").split(",") if x}
    rows = [json.loads(l) for l in open(path) if l.strip() and json.loads(l).get("kind") != "env"]
    if ex:
        rows = [r for r in rows if (str(r.get("source")), str(r.get("start"))) not in ex]
    return rows


def mcnemar_exact(b, c):
    """Exact two-sided McNemar p from discordant counts (b: A only succeeds, c: B only succeeds)."""
    from math import comb
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def rate(rows, pred=lambda r: True, key="exact"):
    sel = [r for r in rows if pred(r)]
    k = sum(1 for r in sel if r.get(key))
    lo, hi = wilson(k, len(sel))
    return k, len(sel), lo, hi
