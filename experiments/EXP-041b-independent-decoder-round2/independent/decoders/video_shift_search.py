"""Pixel-phase / block-offset hypothesis search on temporally averaged luma.
Hypotheses per axis: (r0, delta) with r0 in 0..7 = offset of the first complete 8-row received block,
delta in {0,1} = canvas block index of received block 0.  (r0=0,delta=1 included.)  15..16 per axis."""
import sys, json, time
import numpy as np
sys.path.insert(0, "/tmp/indep2/decoders")
from common import *
from video_decoder import read_frames, BASIS


def mean_luma(path, W, H, flags="bicubic"):
    acc = np.zeros((H, W), np.float64); n = 0
    for Y in read_frames(path, W, H, flags):
        acc += Y; n += 1
    return (acc / n).astype(np.float32), n


def stats_for(Ym, bit_idx, signs, r0, c0, dy, dx):
    H, W = Ym.shape
    nby, nbx = bit_idx.shape
    ni = (H - r0) // 8; nj = (W - c0) // 8
    ni = min(ni, nby - dy); nj = min(nj, nbx - dx)
    if ni <= 4 or nj <= 4:
        return None
    sub = Ym[r0:r0 + 8 * ni, c0:c0 + 8 * nj]
    y = sub.reshape(ni, 8, nj, 8).transpose(0, 2, 1, 3).reshape(ni * nj, 64)
    X = (y @ BASIS.astype(np.float32)).reshape(ni, nj, 10)
    sg = signs[dy:dy + ni, dx:dx + nj].astype(np.float32)
    s = (X * sg).sum(2).reshape(-1).astype(np.float64)
    bi = bit_idx[dy:dy + ni, dx:dx + nj].reshape(-1).astype(np.int64)
    S = np.bincount(bi, weights=s, minlength=108); Q = np.bincount(bi, weights=s * s, minlength=108)
    return S / np.sqrt(np.maximum(Q, 1e-12))


def search(path, key, W, H):
    Ym, nfr = mean_luma(path, W, H)
    nby, nbx = H // 8, W // 8
    bit_idx, signs = layout(key, nby, nbx)
    hits = []; nh = 0
    axis = [(r, d) for r in range(8) for d in (0, 1)]
    for (r0, dy) in axis:
        for (c0, dx) in axis:
            z = stats_for(Ym, bit_idx, signs, r0, c0, dy, dx)
            if z is None: continue
            nh += 1
            ok, ver, cid, bits = decode_symbols(z)
            if ok: hits.append((r0, dy, c0, dx, cid))
    return hits, nh


if __name__ == "__main__":
    man = json.load(open("/tmp/indep2/testset/manifest.json"))
    sel = sys.argv[1:]
    for v in man["video"]:
        if sel and v["file"] not in sel: continue
        t = time.time()
        hits, nh = search("/tmp/indep2/testset/" + v["file"], v["key"], *v["canvas"])
        print(v["file"], "hyps", nh, "hits(r0,dy,c0,dx,cid):", hits, "%.1fs" % (time.time() - t), flush=True)
