"""Synthetic end-to-end test: embed with the spec's formula, AAC/MP3/Opus encode, decode with audio_final."""
import sys, subprocess, json
import numpy as np
sys.path.insert(0, "/tmp/indep2/decoders")
from common import *
from audio_io import load_audio
from audio_final import *

def embed(host, key, cid, level_db, start, copies=1):
    bits = make_payload(cid); coded = encode_payload(bits)
    syms = np.array([1] * 8 + [2 * c - 1 for c in coded], float)
    w1 = np.concatenate([s * burst(key, k, L, FS) for k, s in enumerate(syms)])
    w = np.tile(w1, copies)
    seg = host[start:start + len(w)]
    n = len(seg)
    W = int(0.05 * FS)
    cs = np.concatenate([[0.0], np.cumsum(seg ** 2)])
    idx = np.arange(n); i0 = np.maximum(idx - W // 2, 0); i1 = np.minimum(idx + W // 2, n)
    lr = np.sqrt((cs[i1] - cs[i0]) / (i1 - i0))
    env = np.maximum(lr, 0.1 * np.sqrt(np.mean(host ** 2)) + 1e-6)
    out = host.copy()
    out[start:start + n] += 10 ** (level_db / 20) * env * w[:n]
    return out

def write_wav(path, x):
    import wave
    xi = np.clip(np.round(x * 32767), -32768, 32767).astype('<i2')
    with wave.open(path, 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(FS); f.writeframes(xi.tobytes())

host = load_audio('/tmp/indep2/testset/A02.m4a')
host = np.concatenate([host, host])[:int(18 * FS)]   # 18 s host (A02 reused, tiled)
key = "synthetic-test-key-001"; cid = 12345678
rows = []
for level in [-26, -32, -38, -44, -50]:
    marked = embed(host, key, cid, level, start=int(1.0 * FS))
    write_wav('/tmp/indep2/work/synth/m.wav', marked)
    for codec, ext, args in [("aac", "m4a", ["-c:a", "aac", "-b:a", "64k"]), ("mp3", "mp3", ["-c:a", "libmp3lame", "-b:a", "64k"])]:
        p = f'/tmp/indep2/work/synth/m_{level}.{ext}'
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", '/tmp/indep2/work/synth/m.wav'] + args + [p], check=True)
        r = decode_audio_file(p, key)
        fam = r["info"]["families"][0]
        print(level, codec, "detected", r["detected"], r["content_id"], "(expect %d)" % cid, "Ez %.1f" % fam["Ez"], "tau", fam["tau"], flush=True)
    # wrong key on same file must not validate
r = decode_audio_file('/tmp/indep2/work/synth/m_-26.m4a', "wrong-key")
print("wrong key on -26 dB aac:", r["detected"], r["n_valid"])
