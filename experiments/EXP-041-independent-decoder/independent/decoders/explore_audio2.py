import sys, json, subprocess
sys.path.insert(0, "/tmp/indep/decoders")
import numpy as np
from chip_common import *
from explore_audio import load, man
fs = 48000; L = 4320; LAY = 116 * L

def bandpass(x, lo=500, hi=4000):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / fs)
    X[(f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, len(x))

def env_norm(y, win=0.05, floor=0.1):
    w = int(win * fs)
    p = np.convolve(y ** 2, np.ones(w) / w, mode="same")
    g = np.sqrt(np.mean(y ** 2))
    return y / np.maximum(np.sqrt(p), floor * g)

def xcorr(y, T):
    N = len(y) + len(T)
    n = 1 << (N - 1).bit_length()
    c = np.fft.irfft(np.fft.rfft(y, n) * np.conj(np.fft.rfft(T, n)), n)
    return c[: len(y) - len(T) + 1]   # c[lag] = sum y[lag+i] T[i]

if __name__ == "__main__":
    for e in man["audio"]:
        x = load("/tmp/indep/testset/" + e["file"])
        T = np.concatenate([audio_burst(e["key"], k) for k in range(8)])
        for mode in ["bp", "bp+env"]:
            y = bandpass(x)
            if mode == "bp+env": y = env_norm(y)
            c = xcorr(y, T)
            sd = np.std(c); i = np.argmax(np.abs(c))
            top = np.argsort(-np.abs(c))[:1]
            # list local peaks > 6 sd separated
            order = np.argsort(-np.abs(c)); peaks = []
            for j in order[:2000]:
                if all(abs(j - p) > L for p in peaks): peaks.append(j)
                if len(peaks) >= 3: break
            print(e["file"], mode, [(int(p), round(float(c[p] / sd), 1)) for p in peaks])
