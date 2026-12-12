"""Video luma-marker decoder (clean-room, from CLEAN_ROOM_SPEC.md).

Pipeline: ffmpeg -> rescale to canvas (WxH) -> raw Y planes -> 8x8 orthonormal
DCT at 10 positions -> per-block statistic s = sum_j sign_j * X_j ->
per-symbol accumulation over blocks and frames -> z_k = S_k/sqrt(Q_k)
-> soft Viterbi -> CRC16 + version==1 acceptance.
"""
import subprocess, sys, json, time
import numpy as np
sys.path.insert(0, "/tmp/indep2/decoders")
from common import *

C8 = dct_matrix()


def basis_matrix():
    B = np.zeros((64, 10))
    for j, (u, v) in enumerate(POSITIONS):
        B[:, j] = np.outer(C8[u], C8[v]).reshape(64)   # X[u,v] = sum_ij C[u,i] B[i,j'] C[v,j']
    return B


BASIS = basis_matrix()


def read_frames(path, W, H, scale_flags="bicubic", extra_vf=None, max_frames=None):
    """Yield Y planes (H,W) uint8 after rescaling to canvas size."""
    vf = f"scale={W}:{H}:flags={scale_flags}"
    if extra_vf:
        vf = extra_vf + "," + vf
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-i", path, "-vf", vf, "-pix_fmt", "yuv420p",
           "-f", "rawvideo", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    fsz = W * H * 3 // 2
    n = 0
    while True:
        buf = p.stdout.read(fsz)
        if len(buf) < fsz:
            break
        yield np.frombuffer(buf, dtype=np.uint8, count=W * H).reshape(H, W)
        n += 1
        if max_frames and n >= max_frames:
            break
    p.stdout.close()
    p.kill()
    p.wait()


def block_coeffs(Y, nby, nbx):
    """Y (H,W) -> (nby,nbx,10) DCT coefficients at the 10 marker positions."""
    y = Y.astype(np.float32).reshape(nby, 8, nbx, 8).transpose(0, 2, 1, 3).reshape(nby * nbx, 64)
    return (y @ BASIS.astype(np.float32)).reshape(nby, nbx, 10)


def video_stats(path, key, W, H, scale_flags="bicubic", extra_vf=None, per_frame=False):
    nby, nbx = H // 8, W // 8
    bit_idx, signs = layout(key, nby, nbx)
    bi = bit_idx.reshape(-1).astype(np.int64)
    sg = signs.astype(np.float32)
    S = np.zeros(108)
    Q = np.zeros(108)
    nfr = 0
    for Y in read_frames(path, W, H, scale_flags, extra_vf):
        X = block_coeffs(Y, nby, nbx)
        s = (X * sg).sum(axis=2).reshape(-1).astype(np.float64)
        S += np.bincount(bi, weights=s, minlength=108)
        Q += np.bincount(bi, weights=s * s, minlength=108)
        nfr += 1
    return S, Q, nfr


def decode_stats(S, Q):
    z = S / np.sqrt(np.maximum(Q, 1e-12))
    ok, ver, cid, bits = decode_symbols(z)
    return ok, ver, cid, bits, z


def decode_video(path, key, W, H, scale_flags="bicubic", extra_vf=None):
    S, Q, nfr = video_stats(path, key, W, H, scale_flags, extra_vf)
    ok, ver, cid, bits, z = decode_stats(S, Q)
    return dict(valid=bool(ok), version=ver, content_id=cid if ok else None, nframes=nfr,
                zrms=float(np.sqrt(np.mean(z ** 2))), zmax=float(np.max(np.abs(z))), z=z)


if __name__ == "__main__":
    man = json.load(open("/tmp/indep2/testset/manifest.json"))
    sel = sys.argv[1:]
    for v in man["video"]:
        if sel and v["file"] not in sel:
            continue
        t = time.time()
        r = decode_video("/tmp/indep2/testset/" + v["file"], v["key"], *v["canvas"])
        print(v["file"], r["valid"], r["version"], r["content_id"], "frames", r["nframes"],
              "zrms %.2f zmax %.2f" % (r["zrms"], r["zmax"]), "%.1fs" % (time.time() - t), flush=True)
