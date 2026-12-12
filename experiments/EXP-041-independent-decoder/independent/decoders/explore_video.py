import sys, json, time
sys.path.insert(0, "/tmp/indep/decoders")
from video_decoder import *
man = json.load(open("/tmp/indep/testset/manifest.json"))
for e in man["video"]:
    t = time.time()
    W, H = e["canvas"]
    bit_idx, signs = video_layout(e["key"], W, H)
    frames, native = read_luma_frames("/tmp/indep/testset/" + e["file"], W, H, "bicubic")
    Xm, per = collect_stats(frames, W, H)
    z = symbol_stats_baseline(per, signs, bit_idx)
    ok, cid, bits = try_decode(z)
    cw = np.array(conv_encode(bits)) * 2 - 1
    agree = np.mean(np.sign(z) == cw)
    print(e["file"], native, len(frames), "ok", ok, cid, "agree %.3f" % agree, "zrms %.2f" % np.sqrt(np.mean(z**2)), "t=%.1f" % (time.time() - t), flush=True)
