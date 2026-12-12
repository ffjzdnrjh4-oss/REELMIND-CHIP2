import sys, json, subprocess
sys.path.insert(0, "/tmp/indep/decoders")
import numpy as np
from chip_common import *
man = json.load(open("/tmp/indep/testset/manifest.json"))
def load(path, fs=48000):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(fs), "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)
for e in man["audio"]:
    x = load("/tmp/indep/testset/" + e["file"])
    print(e["file"], len(x), len(x)/48000, "rms %.4f peak %.3f" % (np.sqrt(np.mean(x**2)), np.abs(x).max()))
