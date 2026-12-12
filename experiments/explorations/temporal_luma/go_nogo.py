"""EXPLORATION go/no-go (not pre-registered): chip SER of a time-based global-luma NRZ channel after codecs/geometry. Known sync, baseline = mean of +-12 neighbouring chips."""
import sys, os, subprocess, json
sys.path.insert(0, "/home/user/reelmind-chip2")
import numpy as np
from reelmind_chip import lab, video_io
OUT = "/tmp/explore_temporal"; R = 12.0; NCH = 124
rng = np.random.default_rng(11); c = rng.choice([-1, 1], size=NCH)
def tmap(h, w): return np.random.default_rng(99).random((h, w)).astype(np.float32)
def frame_means(path):
    out, t = [], []
    fps = video_io.probe(path)["fps"]
    for i, (y, _, _) in enumerate(video_io.read_frames(path)): out.append(float(y.mean())); t.append((i + 0.5) / fps)
    return np.array(out), np.array(t)
def chip_means(x, t):
    k = np.floor(t * R).astype(int); mu = np.full(NCH, np.nan)
    for j in range(NCH):
        s = x[k == j]
        if len(s): mu[j] = s.mean()
    ok = ~np.isnan(mu); mu[~ok] = np.interp(np.where(~ok)[0], np.where(ok)[0], mu[ok]); return mu
def decide(mu, mask):
    base = np.array([np.mean(np.concatenate([mu[max(0, j - 12):j], mu[j + 1:j + 13]])) for j in range(NCH)])
    return np.sign((mu - base) * 1.0)
res = []
TF = {"none": None, "crf28": "crf28", "crf33": "crf33", "crf36": "crf36", "hflip": ("hflip", 26), "rot90": ("transpose=1", 26), "rot_p2": ("rotate=2*PI/180:ow=iw:oh=ih:c=black", 26),
      "scale0.5": ("scale=iw/2:ih/2", 26), "crop_center60": ("crop=iw*0.6:ih*0.6", 26), "fps24": ("fps=24", 26)}
for src, st in (("user", 2.0), ("bbb_loop", 0), ("cockatoo", 0.5)):
    if src == "bbb_loop":
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", "2", "-i", "/tmp/corpus/bbb.mp4", "-t", "11", "-an", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", f"{OUT}/clip_bbb_loop.mp4"], check=True)
        canvas = (1280, 720)
    else:
        canvas = lab.native_canvas(src); lab.make_clip(src, st, 11.0, f"{OUT}/clip_{src}.mp4", canvas)
    clip = f"{OUT}/clip_{src}.mp4"; W, H = canvas; fps = video_io.probe(clip)["fps"]; T = tmap(H, W)
    for d in (0.5, 1.0, 2.0):
        def emb(y, i, d=d):
            k = int((i + 0.5) / fps * R); dl = d * c[k] if k < NCH else 0.0
            return np.clip(y.astype(np.float32) + np.floor(dl + T), 0, 255).astype(np.uint8)
        m = f"{OUT}/m.mp4"; lab.mark_clip(clip, m, emb, W, H, crf=18, fps=fps)
        for tn, spec in TF.items():
            tf = f"{OUT}/t.mp4"
            if tn == "none": tf = m
            elif isinstance(spec, str): lab.apply_panel(spec, m, tf)
            else: lab.ffmpeg_filter(m, tf, spec[0], crf=spec[1])
            x, t = frame_means(tf); mu = chip_means(x, t); dec = decide(mu, None)
            ser = float(np.mean(dec != c)); res.append((src, d, tn, round(ser, 3)))
            print(src, d, tn, "chip SER", round(ser, 3), flush=True)
            if tn != "none" and os.path.exists(tf): os.remove(tf)
