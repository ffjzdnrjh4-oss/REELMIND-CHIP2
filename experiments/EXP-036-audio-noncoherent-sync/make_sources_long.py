#!/usr/bin/env python3
"""Two 32 s excerpts (3 copies of the 10.44 s layout fit) for the repeat-combining arm of EXP-036 -> /tmp/aud_corpus (local only)."""
import os, subprocess
import numpy as np
FS = 48000; T = 32.0; OUT = "/tmp/aud_corpus"
def ld(src, ss):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(ss), "-t", str(T), "-i", src, "-vn", "-ac", "1", "-ar", str(FS), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32)
for name, src, ss in (("user_long", "/tmp/corpus/user.mp4", 3), ("speech_long", "/tmp/corpus/speech_diar.wav", 5)):
    x = ld(src, ss); assert len(x) >= int(T * FS) - 5, (name, len(x)); x[: int(T * FS)].tofile(os.path.join(OUT, name + ".f32")); print(name, len(x) / FS)
