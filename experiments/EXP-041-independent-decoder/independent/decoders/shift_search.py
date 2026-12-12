import sys, json
sys.path.insert(0, "/tmp/indep/decoders")
import numpy as np
from video_decoder import *
man = json.load(open("/tmp/indep/testset/manifest.json"))
n = sys.argv[1]
e = [x for x in man["video"] if x["file"].startswith(n)][0]
W, H = e["canvas"]
bit_idx, signs = video_layout(e["key"], W, H)
frames, native = read_luma_frames("/tmp/indep/testset/" + e["file"], W, H, "bicubic")
avg = frames.astype(np.float64).mean(0)
res = []
for cy in range(0, 24):
    for cx in range(0, 24):
        sub = avg[cy:, cx:]
        h = sub.shape[0] // 8 * 8; w = sub.shape[1] // 8 * 8
        X = block_dct_positions(sub[:h, :w], w, h)
        by0, bx0 = cy // 8, cx // 8
        # layout was for block grid of original; shifted so block (0,0) of crop = original block (by0,bx0) if cy%8==0.
        # for non-multiple-of-8 cy, grid in cropped frame starts at pixel offset (8 - cy%8)%8 from crop origin
        oy = (-cy) % 8; ox = (-cx) % 8
        sub2 = avg[cy + oy:, cx + ox:]
        h = sub2.shape[0] // 8 * 8; w = sub2.shape[1] // 8 * 8
        X = block_dct_positions(sub2[:h, :w], w, h)
        by0 = (cy + oy) // 8; bx0 = (cx + ox) // 8
        nby, nbx = h // 8, w // 8
        sg = signs[by0:by0 + nby, bx0:bx0 + nbx].astype(np.float64); bi = bit_idx[by0:by0 + nby, bx0:bx0 + nbx]
        nby = min(nby, sg.shape[0]); nbx = min(nbx, sg.shape[1])
        X = X[:nby, :nbx]; sg = sg[:nby, :nbx]; bi = bi[:nby, :nbx]
        s = (X * sg).sum(-1); n2 = (X ** 2).sum(-1) + 1e-6
        t = s / np.sqrt(n2)
        S = np.bincount(bi.ravel(), weights=t.ravel(), minlength=108)
        Q = np.bincount(bi.ravel(), weights=(t ** 2).ravel(), minlength=108)
        z = S / np.sqrt(Q + 1e-9)
        bits = viterbi_decode(z); ok, ver, cid = check_payload(bits)
        res.append((cy, cx, float(np.sqrt(np.mean(z ** 2))), ok))
res.sort(key=lambda r: -r[2])
print(n, res[:5], "median", np.median([r[2] for r in res]), "any ok", any(r[3] for r in res))
