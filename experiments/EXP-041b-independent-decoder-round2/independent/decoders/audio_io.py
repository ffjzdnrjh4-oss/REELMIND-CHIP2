import subprocess
import numpy as np

def load_audio(path, fs=48000):
    cmd = ["ffmpeg", "-v", "error", "-nostdin", "-i", path, "-vn", "-ac", "1", "-ar", str(fs), "-f", "f32le", "-"]
    out = subprocess.run(cmd, stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(out, dtype=np.float32).astype(np.float64)
