#!/usr/bin/env python3
"""EXP-001 runner.  usage: python3 run.py dev|test  --src <video> [--workers 4] [--trials N]
Reads config.json (pre-registered). Writes results-<phase>.jsonl next to this file. Scratch files go to --work."""
import argparse, json, os, shutil, sys, time, subprocess, platform
from multiprocessing import Pool
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, video_io, transforms, metrics
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.detector import Detector, search_alignment

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, "config.json")))
W, H = CFG["canvas"]
G = {}


def params(method, strength, key):
    m = CFG["methods"][method]
    return Params(method=method, strength=float(strength), key=key, width=W, height=H, n_pos=m["n_pos"],
                  masking=m["masking"], temporal=m["temporal"])


def export_unmarked(src, seg, out):
    s = CFG["segments"][seg]
    fps = video_io.probe(src)["fps"]
    video_io.write_video(video_io.read_frames(src, s["start"], s["duration"]), out, W, H, fps, crf=CFG["export"]["crf"],
                         preset=CFG["export"]["preset"])


def decode(path, p, transform_name, true_bits=None):
    info = video_io.probe(path)
    scale = None if (info["width"], info["height"]) == (W, H) or transform_name == "crop_5_3" else (W, H)
    frames = [y for y, _, _ in video_io.read_frames(path, scale_to=scale)]
    det = Detector(p)
    phase, shift = (0, 0), (0, 0)
    if transform_name == "crop_5_3":
        phase, shift = search_alignment(p, frames[:2], max_shift=2)
    for i, y in enumerate(frames):
        det.update(y, i, phase, shift)
    r = det.result()
    row = {"detected": r.detected, "mean_abs_z": round(r.mean_abs_z, 3), "n_frames": r.n_frames, "content_id_hat": int(r.content_id)}
    if true_bits is not None:
        row["ber"] = metrics.ber(r.bits, true_bits)
        row["exact"] = bool(r.detected and np.array_equal(r.bits, true_bits))
    return row


def marked_job(a):
    """Embed + export one marked clip, then run every transform, decode with the right key (and a wrong key = sham)."""
    t0 = time.time()
    seg, method, strength, trial = a["seg"], a["method"], a["strength"], a["trial"]
    key, other_key = a["key"], a["other_key"]
    work = os.path.join(a["work"], f"{a['phase']}_{method}_{strength}_{seg}_{trial}"); os.makedirs(work, exist_ok=True)
    p, psham = params(method, strength, key), params(method, strength, other_key)
    bits = payload.pack(a["content_id"])
    s = CFG["segments"][seg]
    src_frames = list(video_io.read_frames(a["src"], s["start"], s["duration"]))
    fps = a["fps"]
    out_frames, psnrs = [], []
    te = time.time()
    for i, (y, u, v) in enumerate(src_frames):
        ym = embed_frame(y, bits, p, i)
        psnrs.append(metrics.psnr(y, ym)); out_frames.append((ym, u, v))
    t_embed = time.time() - te
    marked = os.path.join(work, "marked.mp4")
    video_io.write_video(iter(out_frames), marked, W, H, fps, crf=CFG["export"]["crf"], preset=CFG["export"]["preset"])
    base = dict(phase=a["phase"], method=method, strength=strength, segment=seg, trial=trial, key=key, content_id=a["content_id"])
    rows = []
    q = metrics.compare(a["unmarked"][seg], marked)
    rows.append({**base, "kind": "quality", "embed_psnr_y": float(np.mean(psnrs)), "psnr_y_export": q["psnr_y"], "ssim_y_export": q["ssim_y"],
                 "size_ratio": os.path.getsize(marked) / os.path.getsize(a["unmarked"][seg]), "t_embed": t_embed})
    for tn in a["transforms"]:
        out = os.path.join(work, f"{tn}.mp4")
        transforms.apply(transforms.CATALOG[tn], marked, out)
        rows.append({**base, "kind": "marked", "transform": tn, **decode(out, p, tn, bits)})
        if a["sham"]:
            rows.append({**base, "kind": "sham_wrong_key", "transform": tn, **decode(out, psham, tn, bits)})
        os.remove(out)
    shutil.rmtree(work, ignore_errors=True)
    rows.append({**base, "kind": "timing", "t_total": time.time() - t0})
    return rows


def control_job(a):
    """Unmarked clip through the same pipeline + transform, decoded with every (method, key) of the phase."""
    seg, tn = a["seg"], a["transform"]
    work = os.path.join(a["work"], f"ctl_{a['phase']}_{seg}_{tn}"); os.makedirs(work, exist_ok=True)
    out = os.path.join(work, "t.mp4")
    transforms.apply(transforms.CATALOG[tn], a["unmarked"][seg], out)
    rows = []
    for method, strength in a["ops"]:
        for key in a["keys"]:
            rows.append(dict(phase=a["phase"], kind="control_unmarked", method=method, strength=strength, segment=seg, key=key,
                             transform=tn, **decode(out, params(method, strength, key), tn)))
    shutil.rmtree(work, ignore_errors=True)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["dev", "test"]); ap.add_argument("--src", required=True)
    ap.add_argument("--work", default="/tmp/exp001"); ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--ops", help="test phase: JSON {method: strength} chosen on dev")
    ap.add_argument("--trials", type=int)
    a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True)
    info = video_io.probe(a.src)
    env = {"ffmpeg": subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0], "python": platform.python_version(),
           "numpy": np.__version__, "cpus": os.cpu_count(), "src_sha256": video_io.sha256_file(a.src), "src_info": {k: info[k] for k in ("width", "height", "fps", "codec", "duration")}}
    segs = ["dev"] if a.phase == "dev" else CFG["test"]["segments"]
    unmarked = {}
    for seg in segs:
        unmarked[seg] = os.path.join(a.work, f"unmarked_{seg}.mp4"); export_unmarked(a.src, seg, unmarked[seg])
    cfgp = CFG["dev"] if a.phase == "dev" else CFG["test"]
    n_trials = a.trials or (cfgp["trials"] if a.phase == "dev" else cfgp["trials_per_segment"])
    rng = np.random.default_rng(cfgp["seed"])
    keys = {s: [f"{cfgp['key_prefix']}-{s}-{i}" for i in range(n_trials)] for s in segs}
    ids = {s: [int(x) for x in rng.integers(0, 1 << 28, n_trials)] for s in segs}
    if a.phase == "dev":
        ops = [(m, st) for m, c in CFG["methods"].items() for st in c["dev_grid_strength"]]
        tr, sham = CFG["dev"]["transforms"], False
    else:
        ops = list(json.loads(a.ops).items()); tr, sham = CFG["test"]["transforms"], True
    jobs = [dict(phase=a.phase, seg=s, method=m, strength=st, trial=i, key=keys[s][i], other_key=keys[s][(i + 1) % n_trials],
                 content_id=ids[s][i], src=a.src, fps=info["fps"], unmarked=unmarked, transforms=tr, sham=sham, work=a.work)
            for s in segs for (m, st) in ops for i in range(n_trials)]
    cjobs = []
    if a.phase == "test":
        cjobs = [dict(phase=a.phase, seg=s, transform=t, ops=ops, keys=keys[s][: 4], unmarked=unmarked, work=a.work) for s in segs for t in tr]
    out = os.path.join(HERE, f"results-{a.phase}.jsonl")
    t0 = time.time(); done = 0
    with open(out, "w") as f, Pool(a.workers) as pool:
        f.write(json.dumps({"kind": "env", **env, "phase": a.phase, "ops": ops, "n_trials": n_trials}) + "\n")
        for rows in pool.imap_unordered(marked_job, jobs):
            for r in rows: f.write(json.dumps(r) + "\n")
            f.flush(); done += 1
            print(f"[{time.time()-t0:7.1f}s] marked {done}/{len(jobs)}", flush=True)
        for rows in pool.imap_unordered(control_job, cjobs):
            for r in rows: f.write(json.dumps(r) + "\n")
            f.flush()
        print(f"controls {len(cjobs)} done; total {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
