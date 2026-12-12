"""Exploratory: search for a crop (top-left pixel offset up to 8*NB-1) of the received frame.
Hypothesis (cy,cx): received[p] = original[p+cy]. Marker grid starts at received pixel oy=(-cy)%8 and
corresponds to original block ((cy+oy)/8)."""
import sys, json
sys.path.insert(0, "/tmp/indep/decoders")
import numpy as np
from video_decoder import *
man = json.load(open("/tmp/indep/testset/manifest.json"))
def search(avg, bit_idx, signs, NB=3):
    H, W = avg.shape
    out = []
    for oy in range(8):
        for ox in range(8):
            sub = avg[oy:, ox:]
            h = sub.shape[0] // 8 * 8; w = sub.shape[1] // 8 * 8
            X = block_dct_positions(sub[:h, :w], w, h)
            for by0 in range(0, NB + 1):
                for bx0 in range(0, NB + 1):
                    nby = min(h // 8, bit_idx.shape[0] - by0); nbx = min(w // 8, bit_idx.shape[1] - bx0)
                    # received block (i,j) <-> original block (i+by0, j+bx0) for crop  (cy=8*by0-oy, so by0>=1 if oy>0)
                    sg = signs[by0:by0 + nby, bx0:bx0 + nbx].astype(np.float64); bi = bit_idx[by0:by0 + nby, bx0:bx0 + nbx]
                    Xs = X[:nby, :nbx]
                    s = (Xs * sg).sum(-1); t = s / (np.sqrt((Xs ** 2).sum(-1)) + 1e-6)
                    S = np.bincount(bi.ravel(), weights=t.ravel(), minlength=108)
                    Q = np.bincount(bi.ravel(), weights=(t ** 2).ravel(), minlength=108)
                    z = S / np.sqrt(Q + 1e-9)
                    bits = viterbi_decode(z); ok, ver, cid = check_payload(bits)
                    cy = 8 * by0 - oy; cx = 8 * bx0 - ox
                    out.append((float(np.sqrt(np.mean(z ** 2))), cy, cx, ok))
    return sorted(out, reverse=True)
if __name__ == "__main__":
    n = sys.argv[1]; test_crop = len(sys.argv) > 2
    e = [x for x in man["video"] if x["file"].startswith(n)][0]
    W, H = e["canvas"]
    bit_idx, signs = video_layout(e["key"], W, H)
    frames, native = read_luma_frames("/tmp/indep/testset/" + e["file"], W, H, "bicubic")
    avg = frames.astype(np.float64).mean(0)
    if test_crop: avg = avg[5:, 11:]
    r = search(avg, bit_idx, signs)
    print(n, "crop-test" if test_crop else "", r[:4], "median %.3f" % np.median([a[0] for a in r]), "n_ok", sum(a[3] for a in r))
