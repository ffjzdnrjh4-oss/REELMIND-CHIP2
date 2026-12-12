#!/usr/bin/env python3
"""Clean-room video luma-marker decoder (EXP-041 independent implementation).

Usage: video_decoder.py FILE KEY W H     -> prints one JSON line

Algorithm
 1. ffmpeg -> raw yuv420p, Y plane only; if the file size != canvas size it is rescaled to the
    canvas (bicubic first, lanczos as a second attempt).
 2. Per frame, orthonormal 8x8 block DCT (spec definition) at the 10 marker positions.
 3. Key-derived layout (bit_idx, signs) from the spec.
 4. Statistics, each giving a 108-vector z (z>0 <=> coded bit 1):
      baseline : s=sum_j sign_j X_j ; z_k = sum s / sqrt(sum s^2)                (spec baseline)
      cos      : t=s/||X||           ; z_k = sum t / sqrt(sum t^2)                (per-block normalised)
      tavg_cos : same as cos but on the frame-averaged coefficients (suppresses moving content)
      tavg_base: baseline on frame-averaged coefficients
 5. Soft Viterbi (K=7, 133/171, terminated); accept iff CRC16 ok and version==1.
    Variants/scalers are tried in order and the first VALID payload wins.
 6. Fallback (only if nothing valid on the aligned grid): crop search on the frame-averaged luma:
    8x8 pixel phases x block offsets 0..3 (i.e. a top-left crop of up to ~31 px), 'cos' statistic.
    (~1000 extra hypotheses; false-accept risk ~1e-3 per unmarked file via the 20-bit CRC+version check.)
"""
import sys, subprocess, json
import numpy as np
sys.path.insert(0, "/tmp/indep/decoders")
from chip_common import *

def probe_size(path):
    pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                         "stream=width,height", "-of", "csv=p=0", path], capture_output=True, text=True)
    w0, h0 = [int(x) for x in pr.stdout.strip().split(",")[:2]]
    return w0, h0

def read_luma_frames(path, W, H, scaler="bicubic"):
    """uint8 array (F,H,W) of luma, rescaled to canvas W x H if the file size differs."""
    w0, h0 = probe_size(path)
    vf = "format=yuv420p"
    if (w0, h0) != (W, H):
        vf += f",scale={W}:{H}:flags={scaler}+accurate_rnd+full_chroma_int,format=yuv420p"
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-an", "-vf", vf, "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    fs = W * H * 3 // 2
    n = len(raw) // fs
    arr = np.frombuffer(raw[: n * fs], dtype=np.uint8).reshape(n, fs)[:, : W * H].reshape(n, H, W)
    return arr, (w0, h0)

_C = dct_matrix()

def block_dct_positions(img, W, H):
    """img float (H,W) -> (nby,nbx,10): orthonormal 8x8 block DCT coefficients X[u,v] at POS."""
    nby, nbx = H // 8, W // 8
    B = img[: nby * 8, : nbx * 8].reshape(nby, 8, nbx, 8)
    T = np.einsum("ui,aibj->aubj", _C, B, optimize=True)      # vertical transform
    out = np.empty((nby, nbx, 10))
    for j, (u, v) in enumerate(POS):
        out[:, :, j] = T[:, u, :, :] @ _C[v]                  # horizontal transform of row u, take column v
    return out

def frame_features(frames, W, H):
    return np.stack([block_dct_positions(f.astype(np.float64), W, H).astype(np.float32) for f in frames])

def agg(t, idx):
    """t: (F,nby,nbx) block statistics -> z_k = S_k/sqrt(Q_k)."""
    S = np.zeros(108); Q = np.zeros(108)
    for f in range(t.shape[0]):
        tf = t[f].ravel().astype(np.float64)
        S += np.bincount(idx, weights=tf, minlength=108)
        Q += np.bincount(idx, weights=tf * tf, minlength=108)
    return S / np.sqrt(Q + 1e-12)

def variants(P, signs, bit_idx):
    idx = bit_idx.ravel()
    sg = signs[None].astype(np.float32)
    s = (P * sg).sum(-1)
    n = np.sqrt((P ** 2).sum(-1)) + 1e-6
    Pm = P.mean(0, keepdims=True)
    sm = (Pm * sg).sum(-1); nm = np.sqrt((Pm ** 2).sum(-1)) + 1e-6
    return [("baseline", agg(s, idx)), ("cos", agg(s / n, idx)),
            ("tavg_cos", agg(sm / nm, idx)), ("tavg_base", agg(sm, idx))]

def crop_search(frames, bit_idx, signs, NB=3):
    """Hypothesis: received[p] = original[p+c] (top-left crop c<=8*NB+7 px).  Returns (cid, note) or None."""
    avg = frames.astype(np.float64).mean(0)
    H, W = avg.shape
    for oy in range(8):
        for ox in range(8):
            sub = avg[oy:, ox:]
            h = sub.shape[0] // 8 * 8; w = sub.shape[1] // 8 * 8
            X = block_dct_positions(sub[:h, :w], w, h)
            for by0 in range(NB + 1):
                for bx0 in range(NB + 1):
                    if oy == 0 and ox == 0 and by0 == 0 and bx0 == 0:
                        continue   # identical to the aligned attempt already done
                    nby = min(h // 8, bit_idx.shape[0] - by0); nbx = min(w // 8, bit_idx.shape[1] - bx0)
                    sg = signs[by0:by0 + nby, bx0:bx0 + nbx].astype(np.float64)
                    bi = bit_idx[by0:by0 + nby, bx0:bx0 + nbx]
                    Xs = X[:nby, :nbx]
                    t = (Xs * sg).sum(-1) / (np.sqrt((Xs ** 2).sum(-1)) + 1e-6)
                    S = np.bincount(bi.ravel(), weights=t.ravel(), minlength=108)
                    Q = np.bincount(bi.ravel(), weights=(t ** 2).ravel(), minlength=108)
                    ok, ver, cid = check_payload(viterbi_decode(S / np.sqrt(Q + 1e-12)))
                    if ok:
                        return cid, f"crop-search hit: crop=({8*by0-oy},{8*bx0-ox}) px (y,x)"
    return None

def decode_video(path, key, W, H):
    bit_idx, signs = video_layout(key, W, H)
    notes = []
    for scaler in ["bicubic", "lanczos"]:
        frames, native = read_luma_frames(path, W, H, scaler)
        if len(frames) == 0:
            return False, None, "no frames decoded"
        P = frame_features(frames, W, H)
        for name, z in variants(P, signs, bit_idx):
            bits = viterbi_decode(z)
            ok, ver, cid = check_payload(bits)
            if ok:
                return True, cid, f"native={native[0]}x{native[1]} frames={len(frames)} scaler={scaler} stat={name}"
        notes.append(f"native={native[0]}x{native[1]} frames={len(frames)}")
        if native == (W, H):
            break   # a different scaler changes nothing when no rescale is needed
    r = crop_search(frames, bit_idx, signs)
    if r:
        return True, r[0], notes[0] + "; " + r[1]
    return False, None, "no valid payload (CRC/version) with any statistic; " + "; ".join(notes[:1])

if __name__ == "__main__":
    path, key, W, H = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    ok, cid, note = decode_video(path, key, W, H)
    print(json.dumps({"file": path, "detected": ok, "content_id": cid, "notes": note}))
