import sys, json
sys.path.insert(0, "/tmp/indep/decoders")
import numpy as np
from chip_common import *
man = json.load(open("/tmp/indep/testset/manifest.json"))

def agg(s_f, w_f, idx):
    # s_f,w_f: (F,nby,nbx)
    S = np.zeros(108); Q = np.zeros(108)
    for f in range(s_f.shape[0]):
        S += np.bincount(idx, weights=(w_f[f] * s_f[f]).ravel(), minlength=108)
        Q += np.bincount(idx, weights=(w_f[f] ** 2 * (s_f[f] ** 2)).ravel(), minlength=108)
    return S / np.sqrt(Q + 1e-12)

def variants(P, S, E, signs, bit_idx):
    idx = bit_idx.ravel()
    sg = signs[None].astype(np.float32)
    s = (P * sg).sum(-1)                       # (F,nby,nbx)
    n2 = (P ** 2).sum(-1) + 1e-6               # energy at marker positions
    g = np.clip(S / 6.0, 0.05, 2.0)
    out = {}
    out["baseline"] = agg(s, np.ones_like(s), idx)
    out["cos"] = agg(s / np.sqrt(n2), np.ones_like(s), idx)
    out["wsnr"] = agg(s, g / n2, idx)
    out["wsnr_E"] = agg(s, g / (E + 1.0), idx)
    # frame-averaged then block-level
    Pm = P.mean(0, keepdims=True); sm = (Pm * sg).sum(-1); n2m = (Pm ** 2).sum(-1) + 1e-6
    out["tavg_base"] = agg(sm, np.ones_like(sm), idx)
    out["tavg_cos"] = agg(sm / np.sqrt(n2m), np.ones_like(sm), idx)
    out["tavg_wsnr"] = agg(sm, g.mean(0, keepdims=True) / n2m, idx)
    return out

if __name__ == "__main__":
    for e in man["video"]:
        n = e["file"][:3]
        W, H = e["canvas"]
        d = np.load("/tmp/indep/work/%s_feat.npz" % n)
        bit_idx, signs = video_layout(e["key"], W, H)
        res = variants(d["P"], d["S"], d["E"], signs, bit_idx)
        line = n
        for k, z in res.items():
            bits = viterbi_decode(z); ok, ver, cid = check_payload(bits)
            cw = np.array(conv_encode(bits)) * 2 - 1
            line += " | %s %s %.2f" % (k, "OK" if ok else "--", np.mean(np.sign(z) == cw))
        print(line, flush=True)
