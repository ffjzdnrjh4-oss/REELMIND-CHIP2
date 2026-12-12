import sys, json, time
sys.path.insert(0, "/tmp/indep/decoders")
from video_decoder import *
name = sys.argv[1]
man = json.load(open("/tmp/indep/testset/manifest.json"))
e = [x for x in man["video"] if x["file"].startswith(name)][0]
W, H = e["canvas"]
bit_idx, signs = video_layout(e["key"], W, H)
frames, native = read_luma_frames("/tmp/indep/testset/" + e["file"], W, H, "bicubic")
frames = frames[::6]
print(len(frames))
nby, nbx = H // 8, W // 8
res = []
for py in range(8):
    for px in range(8):
        sub = frames[:, py:, px:]
        h = (sub.shape[1] // 8) * 8; w = (sub.shape[2] // 8) * 8
        sub = sub[:, :h, :w]
        Xm, per = collect_stats(sub, w, h)
        bi = bit_idx[: h // 8, : w // 8]; sg = signs[: h // 8, : w // 8]
        z = symbol_stats_baseline(per, sg, bi)
        ok, cid, bits = try_decode(z)
        cw = np.array(conv_encode(bits)) * 2 - 1
        res.append((py, px, np.sqrt(np.mean(z**2)), np.mean(np.sign(z) == cw), ok))
for r in sorted(res, key=lambda r: -r[2])[:6]:
    print(r)
