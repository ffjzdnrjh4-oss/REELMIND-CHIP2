"""Video decoder, variant statistics (weighted matched filter).  Same acceptance rule."""
import sys, json, time
import numpy as np
sys.path.insert(0, "/tmp/indep2/decoders")
from common import *
from video_decoder import read_frames, C8, POSITIONS

# full 64x64 orthonormal 2D-DCT basis: row index = u*8+v, col = pixel i*8+j
B64 = np.zeros((64, 64), dtype=np.float32)
for u in range(8):
    for v in range(8):
        B64[u * 8 + v] = np.outer(C8[u], C8[v]).reshape(64)
POSIDX = [u * 8 + v for (u, v) in POSITIONS]
NOISE_POS = [(1,2),(2,1),(1,5),(5,1),(2,5),(5,2),(3,4),(4,3),(4,4),(0,3),(3,0),(0,4),(4,0),(0,5),(5,0),(1,6),(6,1),(3,5),(5,3)]
NOISEIDX = [u * 8 + v for (u, v) in NOISE_POS]
ACIDX = [i for i in range(1, 64)]


def video_stats_multi(path, key, W, H, scale_flags="bicubic", extra_vf=None, noise_floor=1.0, max_frames=None):
    nby, nbx = H // 8, W // 8
    bit_idx, signs = layout(key, nby, nbx)
    bi = bit_idx.reshape(-1).astype(np.int64)
    sg = signs.reshape(nby * nbx, 10).astype(np.float32)
    acc = {n: np.zeros(108) for n in ["S0", "Q0", "Sw", "Qw", "Sg", "Qg", "Sh", "Qh"]}
    nfr = 0
    for Y in read_frames(path, W, H, scale_flags, extra_vf, max_frames):
        y = Y.astype(np.float32).reshape(nby, 8, nbx, 8).transpose(0, 2, 1, 3).reshape(nby * nbx, 64)
        X = y @ B64.T                     # (nb,64) all DCT coefficients
        std = np.sqrt((X[:, 1:] ** 2).sum(1) / 64.0)
        g = np.clip(std / 6.0, 0.05, 2.0)
        s = (X[:, POSIDX] * sg).sum(1).astype(np.float64)
        En = (X[:, NOISEIDX] ** 2).mean(1).astype(np.float64)
        w = g / (En + noise_floor)
        wh = 1.0 / (En + noise_floor)
        for name, ww in [("0", None), ("w", w), ("g", g), ("h", wh)]:
            ss = s if ww is None else s * ww
            acc["S" + name] += np.bincount(bi, weights=ss, minlength=108)
            acc["Q" + name] += np.bincount(bi, weights=ss * ss, minlength=108)
        nfr += 1
    return acc, nfr


def variants_z(acc):
    out = {}
    for n in ["0", "w", "g", "h"]:
        out["norm_" + n] = acc["S" + n] / np.sqrt(np.maximum(acc["Q" + n], 1e-12))
        out["raw_" + n] = acc["S" + n] / np.sqrt(np.maximum(acc["Q" + n], 1e-12)) * 0 + acc["S" + n]
    return out


if __name__ == "__main__":
    man = json.load(open("/tmp/indep2/testset/manifest.json"))
    sel = sys.argv[1:]
    for v in man["video"]:
        if sel and v["file"] not in sel:
            continue
        t = time.time()
        acc, nfr = video_stats_multi("/tmp/indep2/testset/" + v["file"], v["key"], *v["canvas"])
        zs = variants_z(acc)
        line = [v["file"]]
        for name, z in zs.items():
            ok, ver, cid, bits = decode_symbols(z)
            cw = np.array(conv_encode(bits + [0] * 6)) * 2 - 1
            rho = float(np.dot(z, cw) / (np.linalg.norm(z) * np.sqrt(108)))
            line.append("%s:%s%s r%.2f" % (name, "OK" if ok else "--", cid if ok else "", rho))
        print(" | ".join(line), "%.1fs" % (time.time() - t), flush=True)
