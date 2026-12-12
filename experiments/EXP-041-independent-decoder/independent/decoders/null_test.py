import sys, json
sys.path.insert(0, "/tmp/indep/decoders")
import numpy as np
from chip_common import *
from stat_variants import variants, man
for n in sys.argv[1:]:
    e = [x for x in man["video"] if x["file"].startswith(n)][0]
    W, H = e["canvas"]
    d = np.load("/tmp/indep/work/%s_feat.npz" % n)
    P, S, E = d["P"], d["S"], d["E"]
    bit_idx, signs = video_layout(e["key"], W, H)
    ref = variants(P, S, E, signs, bit_idx)
    nulls = {k: [] for k in ref}
    for t in range(12):
        bi, sg = video_layout("null-key-%d" % t, W, H)
        r = variants(P, S, E, sg, bi)
        for k in r: nulls[k].append(np.sqrt(np.mean(r[k] ** 2)))
    print(n, {k: "%.2f vs null %.2f+-%.2f" % (np.sqrt(np.mean(ref[k]**2)), np.mean(nulls[k]), np.std(nulls[k])) for k in ref if k in ("baseline", "cos", "tavg_cos")})
