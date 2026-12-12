"""Run all video hypotheses for every file; write /tmp/indep2/work/video_results_full.json"""
import sys, json, time
import numpy as np
sys.path.insert(0, "/tmp/indep2/decoders")
from common import *
from video_decoder2 import video_stats_multi, variants_z
from video_shift_search import search

man = json.load(open("/tmp/indep2/testset/manifest.json"))
out = {}
for v in man["video"]:
    t = time.time()
    path = "/tmp/indep2/testset/" + v["file"]
    W, H = v["canvas"]
    acc, nfr = video_stats_multi(path, v["key"], W, H)
    zs = variants_z(acc)
    var = {}
    for name, z in zs.items():
        ok, ver, cid, bits = decode_symbols(z)
        cw = np.array(conv_encode(bits + [0] * 6)) * 2 - 1
        rho = float(np.dot(z, cw) / (np.linalg.norm(z) * np.sqrt(108)))
        var[name] = dict(valid=bool(ok), version=int(ver), content_id=int(cid) if ok else None, rho=rho,
                         zrms=float(np.sqrt(np.mean(z ** 2))), kurt=float(np.mean(z ** 4) / np.mean(z ** 2) ** 2),
                         mean_abs_over_rms=float(np.mean(np.abs(z)) / np.sqrt(np.mean(z ** 2))))
    hits, nh = search(path, v["key"], W, H)
    ids = set(x["content_id"] for x in var.values() if x["valid"]) | set(h[4] for h in hits)
    out[v["file"]] = dict(canvas=v["canvas"], nframes=nfr, variants=var, shift_hyps=nh, shift_hits=len(hits),
                          ids=sorted(ids), baseline_valid=var["norm_0"]["valid"],
                          baseline_id=var["norm_0"]["content_id"], secs=time.time() - t)
    print(v["file"], "baseline", var["norm_0"]["valid"], var["norm_0"]["content_id"], "ids", sorted(ids),
          "shift hits", len(hits), "%.0fs" % (time.time() - t), flush=True)
json.dump(out, open("/tmp/indep2/work/video_results_full.json", "w"), indent=1)
