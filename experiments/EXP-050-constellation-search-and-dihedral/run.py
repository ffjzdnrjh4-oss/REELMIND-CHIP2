#!/usr/bin/env python3
"""EXP-050 runner: python3 run.py [--workers 3] [--only src,...] [--skip-done] [--out results.jsonl]. Clips: /tmp/exp042 (EXP-042's runner builds them).
Pilot arms: every transformed file is decoded under three estimator configs (c24, c128, c128h) with REUSE of identical candidate lists, then, where c128h
fails, by the pilot-free dihedral route. Base arm (no pilots): dihedral route on every transformed file. Controls: unmarked files, pilot route (c128h) and dihedral."""
import argparse, glob, importlib.util, json, os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, perceptual, metrics, geometry as G
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
from reelmind_chip.pipeline import decode_geometric, decode_dihedral
_s = importlib.util.spec_from_file_location("r43", os.path.join(HERE, "..", "EXP-043-pilot-heldout", "run.py")); R43 = importlib.util.module_from_spec(_s); _s.loader.exec_module(R43)
CFG = json.load(open(os.path.join(HERE, "config.json"))); M = CFG["marker"]; C42 = R43.C42
WORK = "/tmp/exp050"; SRC = "/tmp/exp042"; vf_for = R43.vf_for
CONFIGS = [("c24", 24, False), ("c128", 128, False), ("c128h", 128, True)]
_ORIG = G.estimate
STATE = {"cfg": None, "ests": None}


def _estimate_all(mf, key, canvas, K, verbose=False, band=(0.075, 0.26)):
    """Patched geometry.estimate: computes the estimates of all configs once per file (same mean frame) and returns the one of the config being decoded."""
    if STATE["ests"] is None:
        out = {}
        for name, n, hough in CONFIGS:
            G.N_LOCAL_MAXIMA = n; G.HOUGH_ENABLED = hough; t0 = time.time()
            e = _ORIG(mf, key, canvas, K, band=band); out[name] = (e, time.time() - t0)
        STATE["ests"] = out
    return STATE["ests"][STATE["cfg"]][0]


G.estimate = _estimate_all


def _sig(est):
    if est is None: return None
    return tuple((tuple(np.round(np.asarray(c["A"]).ravel(), 3)), tuple(np.round(np.asarray(c["t"]).ravel(), 1))) for c in est.get("cands", [est]))


def P(key, canvas):
    return Params(method="ss", strength=M["alpha"], key=key, width=canvas[0], height=canvas[1], n_pos=M["n_pos"], masking=True, temporal="static", fec=True, mask_floor=M["floor"])


def pilot_decode_configs(tf, p, canvas, ids, K, bits):
    """Decode `tf` under each estimator config; identical candidate lists share one decode. Returns {config: row-dict}."""
    STATE["ests"] = None; res, by_sig = {}, {}
    for name, n, hough in CONFIGS:
        STATE["cfg"] = name
        if STATE["ests"] is not None:
            sg = _sig(STATE["ests"][name][0])
            if sg in by_sig:
                res[name] = {**by_sig[sg], "reused": True}; res[name]["t_est"] = STATE["ests"][name][1]; continue
        first = STATE["ests"] is None; t0 = time.time()
        r = decode_geometric(tf, p, canvas, ids, K, M["sync_frames"], 6, 1e-3, bits, "pilot", 0, band=tuple(M["band"])); dt = time.time() - t0
        ests = STATE["ests"]; t_est_all = sum(v[1] for v in ests.values()) if first else 0.0       # the first decode includes the estimates of all configs
        e = ests[name][0]
        row = {"sync": r["sync"], "route": (e or {}).get("route"), "exact": bool(r.get("exact", False)), "closed_hit": bool(r.get("cs_id") == ids[0] and r.get("cs_accepted", False)),
               "cs_accepted": bool(r.get("cs_accepted", False)), "z_abs": r.get("mean_abs_z"), "n_cands": r.get("n_cands"), "t_dec": max(dt - t_est_all, 0.0), "reused": False}
        res[name] = {**row, "t_est": ests[name][1]}; by_sig[_sig(e)] = row
    return res


def job(a):
    src, st, arm = a["src"], a["start"], a["arm"]; canvas = tuple(a["canvas"]); W, H = canvas
    tmp = os.path.join(WORK, f"{src}_{st}_{arm['name']}"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    marked = os.path.join(tmp, "m.mp4"); bits = payload.pack(a["cid"]); p = P(a["key"], canvas); base = dict(source=src, start=st, arm=arm["name"])
    K, amp = arm.get("K", 0), arm.get("amp", 0.0)
    def emb(y, i):
        out = embed_frame(y, bits, p, i)
        if amp > 0: out = np.clip(np.rint(G.embed_pilots(out.astype(np.float32), y, a["key"], amp, K, band=tuple(M["band"]))), 0, 255).astype(np.uint8)
        return out
    try:
        lab.mark_clip(a["clip"], marked, emb, W, H, crf=M["export_crf"])
    except Exception as e:
        return [{**base, "kind": "error", "stage": "mark", "error": str(e)[:300]}]
    q = metrics.compare(a["unmarked"], marked); v = perceptual.video_visibility(a["unmarked"], marked, step=6, max_frames=8)
    rows = [{**base, "kind": "quality", "psnr_y": q["psnr_y"], "ssim_y": q["ssim_y"], "size_ratio": os.path.getsize(marked) / os.path.getsize(a["unmarked"]), **{f"vis_{k}": val for k, val in v.items() if isinstance(val, (int, float))}}]
    ids = [a["cid"]] + [int(x) for x in np.random.default_rng(a["seed"]).choice(1 << 28, size=999, replace=False)]
    for tn in CFG["transforms"]:
        vf, crf = vf_for(tn, W, H)
        if vf is None: continue
        tf = os.path.join(tmp, tn + ".mp4")
        try:
            lab.ffmpeg_filter(marked, tf, vf, crf=crf)
            if arm["name"] != "base":
                res = pilot_decode_configs(tf, p, canvas, ids, K, bits)
                for cfgname, r in res.items():
                    rows.append({**base, "kind": "geo", "transform": tn, "config": cfgname, **r})
                need_dih = not res["c128h"]["closed_hit"]
            else:
                need_dih = True
            if need_dih:
                t0 = time.time(); d = decode_dihedral(tf, p, canvas, ids, n_decoy_keys=6)
                rows.append({**base, "kind": "dih", "transform": tn, "op": d.get("op"), "ops_tested": d.get("ops_tested"), "closed_hit": bool(d.get("cs_id") == ids[0] and d.get("cs_accepted", False)),
                             "cs_accepted": bool(d.get("cs_accepted", False)), "z_abs": d.get("mean_abs_z"), "t_s": time.time() - t0})
        except Exception as e:
            rows.append({**base, "kind": "geo", "transform": tn, "config": "error", "sync": None, "closed_hit": False, "error": str(e)[:300]})
        if os.path.exists(tf): os.remove(tf)
    if arm["name"] == "K12_a0.6":                                 # controls: one set per clip (both pilot arms share the key and the unmarked input)
        G.N_LOCAL_MAXIMA = 128; G.HOUGH_ENABLED = True
        for tn in ("none", "rot_p2", "hflip", "screen_record"):
            vf, crf = vf_for(tn, W, H); tf = os.path.join(tmp, "c_" + tn + ".mp4")
            try:
                lab.ffmpeg_filter(a["unmarked"], tf, vf, crf=crf)
                STATE["ests"] = None; STATE["cfg"] = "c128h"
                r = decode_geometric(tf, p, canvas, ids, K, M["sync_frames"], 6, 1e-3, None, "pilot", 8, band=tuple(M["band"]))
                rows.append({**base, "kind": "control", "route": "pilot", "transform": tn, "sync": r["sync"], "accepted": bool(r.get("cs_accepted", False)), "null_accepts": r.get("null_accepts", 0), "null_tests": r.get("null_tests", 0)})
                d = decode_dihedral(tf, p, canvas, ids, n_decoy_keys=6, extra_null_keys=8)
                rows.append({**base, "kind": "control", "route": "dihedral", "transform": tn, "sync": None, "accepted": bool(d.get("cs_accepted", False)), "null_accepts": d.get("null_accepts", 0), "null_tests": d.get("null_tests", 0), "ops_tested": d.get("ops_tested")})
            except Exception as e:
                rows.append({**base, "kind": "control", "transform": tn, "error": str(e)[:300]})
            if os.path.exists(tf): os.remove(tf)
    shutil.rmtree(tmp, ignore_errors=True); return rows


def completed(here):
    done = set()
    for f in glob.glob(os.path.join(here, "results*.jsonl")):
        for line in open(f):
            if line.strip():
                r = json.loads(line)
                if r.get("kind") == "quality": done.add((r["source"], r["start"], r["arm"]))
    return done


def build_jobs(only=None):
    rng = np.random.default_rng(CFG["seed"]); jobs = []; os.makedirs(WORK, exist_ok=True)
    for src, d in C42["sources"].items():
        canvas = lab.native_canvas(src)
        for st in d["starts"]:
            cid = int(rng.integers(0, 1 << 28)); seed_ids = int(rng.integers(0, 2**31)); key = f"{CFG['key_prefix']}-{src}-{st}"
            if only and src not in only: continue
            clip, unmarked = f"{SRC}/clip_{src}_{st}.mp4", f"{SRC}/unmarked_{src}_{st}.mp4"
            for arm in [CFG["reference_arm"]] + CFG["arms"]:
                jobs.append(dict(src=src, start=st, canvas=canvas, clip=clip, unmarked=unmarked, arm=arm, cid=cid, key=key, seed=seed_ids))
    return jobs


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--workers", type=int, default=3); ap.add_argument("--only", default=""); ap.add_argument("--skip-done", action="store_true")
    ap.add_argument("--out", default=os.path.join(HERE, "results.jsonl")); ap.add_argument("--mem-gb", type=float, default=6.0); a = ap.parse_args()
    jobs = build_jobs([s for s in a.only.split(",") if s])
    if a.skip_done:
        d = completed(HERE); jobs = [j for j in jobs if (j["src"], j["start"], j["arm"]["name"]) not in d]; print(len(jobs), "jobs left", flush=True)
    lab.run_jobs(jobs, job, a.out, a.workers, header=lab.env_header({"exp": "EXP-050", "jobs": len(jobs)}), label="exp050", mem_gb=a.mem_gb)
    print("done")


if __name__ == "__main__":
    main()
