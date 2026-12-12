#!/usr/bin/env python3
import json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, fec
from reelmind_chip.spec import Params
from reelmind_chip.pipeline import decode_closed_set, decode_file
CFG = json.load(open(os.path.join(HERE, "config.json"))); C29 = json.load(open(os.path.join(ROOT, "experiments", "EXP-029-corpus-replication", "config.json")))
WORK = "/tmp/exp029"
def P(key, cond, canvas):
    b = C29["marker_base"]; return Params(method="ss", strength=float(cond["alpha"]), key=key, width=canvas[0], height=canvas[1], n_pos=cond["n_pos"], masking=b["masking"], temporal=b["temporal"], fec=b["fec"], mask_floor=float(cond["floor"]))
def job(a):
    src, st, tn, kind = a["src"], a["start"], a["transform"], a["kind"]; canvas = tuple(a["canvas"]); cond = a["cond"]
    p = P(a["key"], cond, canvas); tmp = os.path.join(WORK, f"e31_{kind}_{src}_{st}_{cond['name']}_{tn}"); os.makedirs(tmp, exist_ok=True); tf = os.path.join(tmp, "t.mp4")
    lab.apply_panel(tn, a["file"], tf)
    ids = [a["cid"]] + [int(x) for x in np.random.default_rng(a["seed"]).choice(1 << 28, size=CFG["candidate_set_size"] - 1, replace=False)]
    r = decode_closed_set(tf, p, canvas, ids, CFG["n_decoy_keys_for_calibration"], CFG["alpha"], CFG["extra_null_keys_per_file"])
    blind = decode_file(tf, [("k", p, "none")], canvas, payload.pack(a["cid"]))["k"] if kind == "marked" else None
    shutil.rmtree(tmp, ignore_errors=True)
    return [{"kind": kind, "source": src, "start": st, "cond": cond["name"], "transform": tn, "closed_hit": bool(r["id"] == a["cid"] and r["accepted"]), "accepted_any": bool(r["accepted"]), "id_correct": r["id"] == a["cid"],
             "score": r["score"], "threshold": r["threshold"], "sigma_null": r["sigma_null"], "null_accepts": r["null_accepts"], "null_tests": r["null_tests"], "blind_exact": (blind or {}).get("exact"), "mean_abs_z": (blind or {}).get("mean_abs_z")}]
def main():
    rng = np.random.default_rng(C29["seed"]); jobs = []
    for src, d in C29["sources"].items():
        canvas = lab.native_canvas(src)
        for st in d["starts"]:
            cid = int(rng.integers(0, 1 << 28))
            for cond in C29["conditions"]:
                if cond["name"] not in ("a8_n10", "a6_n10"): continue
                for tn in CFG["transforms"]:
                    jobs.append(dict(kind="marked", src=src, start=st, canvas=canvas, cond=cond, cid=cid, transform=tn, file=f"{WORK}/marked_{src}_{st}_{cond['name']}.mp4", key=f"{C29['key_prefix']}-{src}-{st}", seed=hash((src, st)) % 2**31))
            for tn in CFG["transforms"]:
                jobs.append(dict(kind="unmarked", src=src, start=st, canvas=canvas, cond=C29["conditions"][0], cid=cid, transform=tn, file=f"{WORK}/unmarked_{src}_{st}.mp4", key=f"{C29['key_prefix']}-{src}-{st}", seed=hash((src, st)) % 2**31))
    lab.run_jobs(jobs, job, os.path.join(HERE, "results.jsonl"), 4, header=lab.env_header({"exp": "EXP-031", "jobs": len(jobs)}), label="cs")
if __name__ == "__main__": main()
