import json
v = json.load(open("/tmp/indep2/work/video_results_full.json"))
a = json.load(open("/tmp/indep2/work/audio_results_full.json"))
dv = json.load(open("/tmp/indep2/work/decoy_video.json"))
da = json.load(open("/tmp/indep2/work/decoy_audio.json"))
res = []; rows_v = []; rows_a = []
for f in sorted(v):
    r = v[f]
    ids = r["ids"]
    det = len(ids) == 1 and r["baseline_valid"]
    assert (len(ids) == 0) or (r["baseline_valid"] and len(ids) == 1), (f, ids, r["baseline_valid"])
    res.append(dict(file=f, detected=bool(det), content_id=ids[0] if det else None))
    b = r["variants"]["norm_0"]
    nv = sum(1 for x in r["variants"].values() if x["valid"])
    rows_v.append((f, r["canvas"], r["nframes"], det, ids[0] if det else None, b["zrms"], b["kurt"], b["rho"], nv, r["shift_hits"],
                   sum(o["zrms"] for o in dv[f]) / 2))
for f in sorted(a):
    r = a[f]
    det = r["detected"]
    res.append(dict(file=f, detected=bool(det), content_id=r["content_id"] if det else None))
    fam = r["info"]["families"][0]
    gv = r["info"]["grid"][0]
    valid = [h for h in r["hyps"] if h["valid"]]
    rows_a.append((f, det, r["content_id"], fam["tau"], fam["Ez"], gv["Ez"], r["n_hyps"], r["n_valid"],
                   (valid[0]["copies"], valid[0]["data_rms"], valid[0]["pre_z"]) if valid else None,
                   max(x for x in da[f]["top_Ez"])))
json.dump(res, open("/tmp/indep2/results.json", "w"), indent=1)
print(len(res), "entries;", sum(x["detected"] for x in res), "detected")
print("VIDEO"); [print(r) for r in rows_v]
print("AUDIO"); [print(r) for r in rows_a]
