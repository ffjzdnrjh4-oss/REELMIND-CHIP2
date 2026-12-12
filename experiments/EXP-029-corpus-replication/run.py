#!/usr/bin/env python3
"""EXP-029 runner: python3 run.py [--work /tmp/exp029] [--workers 4]. Corpus: see experiments/corpus/MANIFEST.json."""
import argparse, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, video_io, metrics, lab
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.pipeline import decode_file
CFG = json.load(open(os.path.join(HERE, "config.json")))


def P(key, cond, canvas):
    b = CFG["marker_base"]
    return Params(method="ss", strength=float(cond["alpha"]), key=key, width=canvas[0], height=canvas[1], n_pos=cond["n_pos"], masking=b["masking"], temporal=b["temporal"], fec=b["fec"], mask_floor=float(cond["floor"]))


def job(a):
    src, start, cond = a["src"], a["start"], a["cond"]; canvas = tuple(a["canvas"])
    base = dict(source=src, start=start, cond=cond["name"], alpha=cond["alpha"], n_pos=cond["n_pos"])
    marked = os.path.join(a["work"], f"marked_{src}_{start}_{cond['name']}.mp4")
    bits = payload.pack(a["cid"]); p = P(a["key"], cond, canvas)
    lab.mark_clip(a["clip"], marked, lambda y, i: embed_frame(y, bits, p, i), canvas[0], canvas[1], crf=CFG["export_crf"])
    q = metrics.compare(a["unmarked"], marked)
    rows = [{**base, "kind": "quality", "psnr_y": q["psnr_y"], "ssim_y": q["ssim_y"], "size_ratio": os.path.getsize(marked) / os.path.getsize(a["unmarked"])}]
    tmp = os.path.join(a["work"], f"t_{src}_{start}_{cond['name']}"); os.makedirs(tmp, exist_ok=True)
    for tn in CFG["transforms"]:
        tf = os.path.join(tmp, tn + ".mp4"); lab.apply_panel(tn, marked, tf)
        res = decode_file(tf, [("key", p, "none"), ("wrong", P(a["wrong"], cond, canvas), "none")], canvas, bits, keep_z=True)
        for lbl, r in res.items():
            rows.append({**base, "kind": "marked" if lbl == "key" else "sham_wrong_key", "transform": tn, **r})
        os.remove(tf)
    shutil.rmtree(tmp, ignore_errors=True); return rows


def control_job(a):
    src, start, tn = a["src"], a["start"], a["transform"]; canvas = tuple(a["canvas"])
    tmp = os.path.join(a["work"], f"c_{src}_{start}_{tn}"); os.makedirs(tmp, exist_ok=True); tf = os.path.join(tmp, "t.mp4")
    lab.apply_panel(tn, a["unmarked"], tf)
    specs = [(k, P(k, CFG["conditions"][0], canvas), "none") for k in a["keys"]]
    rows = [{"kind": "control_unmarked", "source": src, "start": start, "transform": tn, "key": k, **r} for k, r in decode_file(tf, specs, canvas, None).items()]
    shutil.rmtree(tmp, ignore_errors=True); return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--work", default="/tmp/exp029"); ap.add_argument("--workers", type=int, default=4); a = ap.parse_args()
    os.makedirs(a.work, exist_ok=True); rng = np.random.default_rng(CFG["seed"]); jobs, cjobs = [], []
    for src, d in CFG["sources"].items():
        canvas = lab.native_canvas(src)
        for st in d["starts"]:
            clip = os.path.join(a.work, f"clip_{src}_{st}.mp4"); lab.make_clip(src, st, CFG["clip_s"], clip, canvas)
            unmarked = os.path.join(a.work, f"unmarked_{src}_{st}.mp4")
            video_io.write_video(video_io.read_frames(clip), unmarked, canvas[0], canvas[1], video_io.probe(clip)["fps"], crf=CFG["export_crf"])
            cid = int(rng.integers(0, 1 << 28))
            for cond in CFG["conditions"]:
                jobs.append(dict(src=src, start=st, canvas=canvas, clip=clip, unmarked=unmarked, cond=cond, cid=cid, key=f"{CFG['key_prefix']}-{src}-{st}", wrong=f"{CFG['key_prefix']}-{src}-{st}-wrong", work=a.work))
            for tn in CFG["transforms"]:
                cjobs.append(dict(src=src, start=st, canvas=canvas, unmarked=unmarked, transform=tn, keys=[f"{CFG['key_prefix']}-ctl-{i}" for i in range(2)], work=a.work))
    out = os.path.join(HERE, "results.jsonl")
    rows = lab.run_jobs(jobs, job, out, a.workers, header=lab.env_header({"exp": "EXP-029", "jobs": len(jobs)}), label="mark")
    with open(out, "a") as f, __import__("multiprocessing").Pool(a.workers) as pool:
        for r in pool.imap_unordered(control_job, cjobs):
            for row in r: f.write(json.dumps(row) + "\n")
    print("done")


if __name__ == "__main__":
    main()
