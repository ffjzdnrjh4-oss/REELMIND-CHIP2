import sys; sys.path.insert(0,"/home/user/reelmind-chip2")
import numpy as np
from reelmind_chip import video_io, lab
def series(path, grid=6):
    g, med = [], []
    for y, _, _ in video_io.read_frames(path):
        h, w = y.shape; hh, ww = h // grid * grid, w // grid * grid
        cells = y[:hh, :ww].reshape(grid, hh // grid, grid, ww // grid).mean(axis=(1, 3))
        g.append(float(y.mean())); med.append(float(np.median(cells)))
    return np.array(g), np.array(med), video_io.probe(path)["fps"]
def resid(x, fps, win_s=0.8):
    k = int(win_s * fps) | 1; pad = k // 2; xp = np.pad(x, pad, mode="edge")
    sm = np.array([np.median(xp[i:i + k]) for i in range(len(x))]); return x - sm
for src, st in (("user", 12), ("user", 22), ("cockatoo", 0.5), ("cockatoo", 5), ("bbb", 0.2), ("bikes", 3.5)):
    g, m, fps = series(f"/tmp/exp029/unmarked_{src}_{st}.mp4")
    for nm, x in (("global", g), ("median6x6", m)):
        r = resid(x, fps); C = max(1, int(round(fps / 12)))
        n = len(r) // C * C; chip = r[:n].reshape(-1, C).mean(axis=1)
        print(f"{src}@{st} {nm}: fps {fps:.0f}, frames {len(x)}, std per-frame resid {r.std():.3f}, per-chip(12/s) resid std {chip.std():.3f} gray levels, MAD-based {1.4826*np.median(np.abs(chip-np.median(chip))):.3f}")
