#!/usr/bin/env python3
"""EXP-021 runner. usage: python3 run.py --src <user video>"""
import argparse, importlib.util, json, os, platform, shutil, subprocess, sys, time
from multiprocessing import Pool
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, video_io, transforms, metrics
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.pipeline import decode_file
spec = importlib.util.spec_from_file_location("exp005run", os.path.join(ROOT, "experiments", "EXP-005-content-generalisation", "run.py"))
E5 = importlib.util.module_from_spec(spec); sys.modules["exp005run"] = E5; spec.loader.exec_module(E5)
CFG = json.load(open(os.path.join(HERE, "config.json"))); B = CFG["ss_base"]


def P(key, cond, canvas):
    return Params(method="ss", strength=float(cond["alpha"]), key=key, width=canvas[0], height=canvas[1], n_pos=cond["n_pos"], band=cond["band"], masking=B["masking"], temporal=B["temporal"], fec=B["fec"], mask_floor=float(cond["floor"]))


def build_cmd(c, src, dur):
    cmd = E5.SRC_CMD["real_portrait"](src); cmd[1] = "24"
    if c == "real_portrait_inv": cmd[-1] = cmd[-1] + ",negate"
    if c == "real_portrait_b": cmd[1] = "8"
    return cmd + ["-t", str(dur)]


def job(a):
    c, trial, cond = a["content"], a["trial"], a["cond"]; canvas = tuple(CFG["contents"][c]["canvas"])
    work = os.path.join(a["work"], f"{c}_{trial}_{a['dur']}_{cond['band']}{cond['n_pos']}_{cond['alpha']}"); os.makedirs(work, exist_ok=True)
    bits = payload.pack(a["content_id"]); p = P(a["key"], cond, canvas); frames = video_io.read_frames(a["srcfile"]); marked = os.path.join(work, "m.mp4")
    video_io.write_video(iter([(embed_frame(y, bits, p, i), u, v) for i, (y, u, v) in enumerate(frames)]), marked, canvas[0], canvas[1], 30.0, crf=18, preset="medium")
    base = dict(content=c, trial=trial, dur=a["dur"], band=cond["band"], n_pos=cond["n_pos"], alpha=cond["alpha"], floor=cond["floor"], key=a["key"]); q = metrics.compare(a["unmarked"], marked)
    rows = [{**base, "kind": "quality", "psnr_y_export": q["psnr_y"], "ssim_y_export": q["ssim_y"], "size_ratio": os.path.getsize(marked) / os.path.getsize(a["unmarked"])}]
    for tn in CFG["transforms"]:
        tf = os.path.join(work, tn + ".mp4"); transforms.apply(transforms.CATALOG[tn], marked, tf)
        rows.append({**base, "kind": "transform_size", "transform": tn, "bytes": os.path.getsize(tf)})
        for lab, r in decode_file(tf, [("key", p, "none"), ("wrong", P(a["wrong"], cond, canvas), "none")], canvas, bits).items():
            rows.append({**base, "kind": "marked" if lab == "key" else "sham_wrong_key", "transform": tn, **r})
        os.remove(tf)
    shutil.rmtree(work, ignore_errors=True); return rows


def control_job(a):
    c, tn = a["content"], a["transform"]; canvas = tuple(CFG["contents"][c]["canvas"]); work = os.path.join(a["work"], f"ctl_{c}_{a['dur']}_{tn}"); os.makedirs(work, exist_ok=True)
    tf = os.path.join(work, "t.mp4"); transforms.apply(transforms.CATALOG[tn], a["unmarked"], tf)
    specs = [(k, P(k, CFG["conditions"][0], canvas), "none") for k in a["keys"]]
    rows = [{"kind": "control_unmarked", "content": c, "dur": a["dur"], "transform": tn, "key": k, **r} for k, r in decode_file(tf, specs, canvas, None).items()]
    shutil.rmtree(work, ignore_errors=True); return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--src", required=True); ap.add_argument("--work", default="/tmp/exp021"); ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args(); os.makedirs(a.work, exist_ok=True); srcfile, unmarked = {}, {}
    for c, d in CFG["contents"].items():
        for dur in CFG["durations_s"]:
            k = (c, dur); srcfile[k] = os.path.join(a.work, f"src_{c}_{dur}.mp4")
            subprocess.run(E5.FF + build_cmd(c, a.src, dur) + E5.ENC[2:] + [srcfile[k]], check=True)
            unmarked[k] = os.path.join(a.work, f"unmarked_{c}_{dur}.mp4"); video_io.write_video(video_io.read_frames(srcfile[k]), unmarked[k], d["canvas"][0], d["canvas"][1], 30.0, crf=18, preset="medium")
    n = CFG["trials_per_content"]; rng = np.random.default_rng(CFG["seed"]); jobs = []
    for c in CFG["contents"]:
        for t in range(n):
            cid = int(rng.integers(0, 1 << 28))
            for dur in CFG["durations_s"]:
                for cond in CFG["conditions"]:
                    jobs.append(dict(content=c, trial=t, dur=dur, cond=cond, key=f"{CFG['key_prefix']}-{c}-{t}", wrong=f"{CFG['key_prefix']}-{c}-{(t + 1) % n}x", content_id=cid, srcfile=srcfile[(c, dur)], unmarked=unmarked[(c, dur)], work=a.work))
    jobs.sort(key=lambda j: -j["dur"])
    cj = [dict(content=c, dur=dur, transform=tn, keys=[f"{CFG['key_prefix']}-ctl-{i}" for i in range(2)], unmarked=unmarked[(c, dur)], work=a.work) for c in CFG["contents"] for dur in CFG["durations_s"] for tn in CFG["transforms"]]
    t0 = time.time(); done = 0
    with open(os.path.join(HERE, "results.jsonl"), "w") as f, Pool(a.workers) as pool:
        f.write(json.dumps({"kind": "env", "ffmpeg": subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0], "python": platform.python_version(), "numpy": np.__version__, "src_sha256": video_io.sha256_file(a.src), "jobs": len(jobs)}) + "\n")
        for rows in pool.imap_unordered(job, jobs):
            for r in rows: f.write(json.dumps(r) + "\n")
            f.flush(); done += 1; print(f"[{time.time()-t0:6.0f}s] {done}/{len(jobs)}", flush=True)
        for rows in pool.imap_unordered(control_job, cj):
            for r in rows: f.write(json.dumps(r) + "\n")
    print(f"done {time.time()-t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
