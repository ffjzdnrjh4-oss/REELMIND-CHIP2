"""Audio round-trips through ffmpeg codecs for closed-loop level search (audio_v2.autotune_level). Stand-ins for re-encoding, NOT any platform's pipeline."""
import os, subprocess, tempfile
import numpy as np

CODECS = {
    "aac128": (["-c:a", "aac", "-b:a", "128k"], "m4a"), "aac64": (["-c:a", "aac", "-b:a", "64k"], "m4a"), "aac32": (["-c:a", "aac", "-b:a", "32k"], "m4a"),
    "mp3_64": (["-c:a", "libmp3lame", "-b:a", "64k"], "mp3"), "opus24": (["-c:a", "libopus", "-b:a", "24k"], "opus"),
}


def roundtrip(y, fs, name):
    """Encode float mono signal y (fs Hz) with the named codec and decode back to float64 at fs. Encoder delay is NOT removed (the detector syncs)."""
    args, ext = CODECS[name]
    with tempfile.TemporaryDirectory() as d:
        mid = os.path.join(d, "m." + ext)
        subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "f32le", "-ar", str(fs), "-ac", "1", "-i", "-"] + args + [mid], input=np.asarray(y, dtype="<f4").tobytes(), check=True)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", mid, "-ac", "1", "-ar", str(fs), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype="<f4").astype(np.float64)
