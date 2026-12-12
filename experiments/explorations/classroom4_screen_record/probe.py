#!/usr/bin/env python3
"""Exploration (NOT pre-registered): why does classroom@4 screen_record fail with every arm and both estimators in EXP-046 while classroom@20 now decodes?
Rebuilds the K12_a1.0 marked clip (same key as EXP-046), applies the screen_record chain, and lists the pilot candidates (A, t, coherence) with the payload statistic
of each candidate evaluated on 4 frames (the selection rule used by decode_geometric) and on 40 frames, next to the true geometry of the chain."""
import importlib.util, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, ROOT); os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np
from reelmind_chip import payload, lab, video_io, geometry as G
from reelmind_chip.detector import Detector
from reelmind_chip.spec import Params
from reelmind_chip.embedder import embed_frame
_s = importlib.util.spec_from_file_location("e46", os.path.join(ROOT, "experiments", "EXP-046-pilot-translation-fix", "run.py")); E = importlib.util.module_from_spec(_s); sys.modules["e46"] = E; _s.loader.exec_module(E)
SRC = "/tmp/exp042"; W0 = "/tmp/probe_c4"; os.makedirs(W0, exist_ok=True)
src, st, amp, K = "classroom", int(sys.argv[1]) if len(sys.argv) > 1 else 4, float(sys.argv[2]) if len(sys.argv) > 2 else 1.0, 12
canvas = lab.native_canvas(src); W, H = canvas; key = f"exp046-{src}-{st}"; bits = payload.pack(123456); p = E.P(key, canvas)
marked = f"{W0}/m_{st}_{amp}.mp4"
if not os.path.exists(marked):
    def emb(y, i):
        out = embed_frame(y, bits, p, i)
        return np.clip(np.rint(G.embed_pilots(out.astype(np.float32), y, key, amp, K, band=(0.075, 0.26))), 0, 255).astype(np.uint8)
    lab.mark_clip(f"{SRC}/clip_{src}_{st}.mp4", marked, emb, W, H, crf=18)
vf, crf = E.vf_for("screen_record", W, H); tf = f"{W0}/sr_{st}_{amp}.mp4"
if not os.path.exists(tf): lab.ffmpeg_filter(marked, tf, vf, crf=crf)
G.N_CANDIDATES = int(sys.argv[3]) if len(sys.argv) > 3 else 6
frames = [y for y, _, _ in video_io.read_frames(tf)]; idx = np.linspace(0, len(frames) - 1, min(60, len(frames))).astype(int)
mf, _ = G.mean_frame([frames[i] for i in idx]); est = G.estimate(mf, key, canvas, K, band=(0.075, 0.26))
s_true = 1000.0 / W; print("frames", len(frames), frames[0].shape, "canvas", canvas, "true scale (canvas->received)", round(s_true, 4), "true t ~ (40, %.1f)" % ((1920 - int(1000 * H / W) // 2 * 2) // 2))
if est is None:
    print("no estimate"); sys.exit()
print("cands:")
for c in est.get("cands", [est]):
    A, t = np.asarray(c["A"]), np.asarray(c["t"])
    res = {}
    for nfr in (4, 40):
        sidx = np.linspace(0, len(frames) - 1, min(nfr, len(frames))).astype(int); rs = G.Resampler(c["A"], c["t"], (H, W), frames[0].shape); dd = Detector(p)
        for i in sidx: dd.update(rs.apply(frames[i]), int(i))
        res[nfr] = dd.result().mean_abs_z
    print(f"  A={np.round(A, 4).tolist()} t={np.round(t, 1).tolist()} coh={c.get('coherence', float('nan')):.3f} inl={c.get('inliers')}  z(4 frames)={res[4]:.2f} z(40 frames)={res[40]:.2f}")
