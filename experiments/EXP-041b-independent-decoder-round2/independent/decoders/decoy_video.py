"""Wrong-key (decoy) check for video: each file decoded with another file's key (same canvas size needed -> only layout key swapped)."""
import sys, json
import numpy as np
sys.path.insert(0, "/tmp/indep2/decoders")
from video_decoder import *
man = json.load(open("/tmp/indep2/testset/manifest.json"))
keys = [v["key"] for v in man["video"]]
n = fa = 0; res = {}
for i, v in enumerate(man["video"]):
    out = []
    for off in (5, 11):
        dk = keys[(i + off) % len(keys)]
        r = decode_video("/tmp/indep2/testset/" + v["file"], dk, *v["canvas"])
        n += 1; fa += int(r["valid"])
        out.append(dict(decoy_key=dk, valid=r["valid"], zrms=r["zrms"], zmax=r["zmax"]))
    res[v["file"]] = out
    print(v["file"], [(o["valid"], round(o["zrms"], 2)) for o in out], flush=True)
print("TOTAL decoy hypotheses", n, "valid", fa)
json.dump(res, open("/tmp/indep2/work/decoy_video.json", "w"), indent=1)
