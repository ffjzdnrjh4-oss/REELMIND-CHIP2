import sys, json
sys.path.insert(0, "/tmp/indep/decoders")
import numpy as np
from audio_decoder import *
man = json.load(open("/tmp/indep/testset/manifest.json"))
fs = 48000; L = 4320; LAY = 116 * L
def nc_sync(y, key, smin=-4*fs, smax=4*fs):
    N = len(y)
    ss = np.arange(smin, smax + 1)
    M = np.zeros(len(ss)); n = np.zeros(len(ss))
    for k in range(108):
        b = audio_burst(key, 8 + k, fs)
        c = xcorr(y, b) / np.sqrt(L)     # c[lag], lag 0..N-L
        pos = ss + (8 + k) * L
        valid = (pos >= 0) & (pos <= N - L)
        M[valid] += c[pos[valid]] ** 2
        n[valid] += 1
    return ss, M, n
for e in man["audio"]:
    if e["file"][:3] not in sys.argv[1:]: continue
    x = load_audio("/tmp/indep/testset/" + e["file"])
    y = env_norm(bandpass(x, fs), fs)
    ss, M, n = nc_sync(y, e["key"])
    # z-score of mean-square given n slots: unit variance noise-> E=1 ; compare
    stat = (M - n) / np.sqrt(2 * np.maximum(n, 1))
    ok = n >= 40
    i = np.argmax(np.where(ok, stat, -1e9))
    order = np.argsort(-np.where(ok, stat, -1e9))
    pk = []
    for j in order[:5000]:
        if all(abs(j - p) > L // 2 for p in pk): pk.append(j)
        if len(pk) >= 4: break
    print(e["file"], [(int(ss[p]), round(float(stat[p]), 1), int(n[p])) for p in pk])
