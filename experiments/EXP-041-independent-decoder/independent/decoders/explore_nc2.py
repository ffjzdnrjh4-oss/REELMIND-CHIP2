import sys, json
sys.path.insert(0, "/tmp/indep/decoders")
import numpy as np
from audio_decoder import *
from explore_nc import nc_sync
man = json.load(open("/tmp/indep/testset/manifest.json"))
fs = 48000; L = 4320
for e in man["audio"]:
    if e["file"][:3] not in sys.argv[1:]: continue
    x = load_audio("/tmp/indep/testset/" + e["file"])
    yb = bandpass(x, fs)
    variants = {"bp": yb, "env": env_norm(yb, fs), "white": spectral_whiten(yb, fs), "white+env": env_norm(spectral_whiten(yb, fs), fs),
                "env+white": spectral_whiten(env_norm(yb, fs), fs)}
    for name, y in variants.items():
        ss, M, n = nc_sync(y, e["key"], -2*fs, 2*fs)
        ok = n >= 100
        stat = np.where(ok, M / np.maximum(n, 1), -1)
        i = np.argmax(stat); rest = np.delete(stat, range(max(0, i - 3000), i + 3000))
        # peak margin in robust sigmas
        med = np.median(rest[rest > 0]); mad = np.median(np.abs(rest[rest > 0] - med)) * 1.4826
        # decode at the peak
        b = [audio_burst(e["key"], 8 + k, fs) for k in range(108)]
        z, cnt = despread(y, int(ss[i]), b, L, 116 * L, False)
        bits = viterbi_decode(z); okp, ver, cid = check_payload(bits)
        cw = np.array(conv_encode(bits)) * 2 - 1
        print(e["file"], name, "peak at", int(ss[i]), "meanz2 %.2f" % stat[i], "median %.2f" % med, "margin %.1f mads" % ((stat[i] - med) / mad), "valid", okp, "agree %.2f" % np.mean(np.sign(z) == cw))
