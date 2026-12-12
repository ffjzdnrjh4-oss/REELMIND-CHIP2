"""Video ingestion and raw frame I/O via the system ffmpeg/ffprobe (no extra Python dependencies)."""
import hashlib, json, subprocess
import numpy as np

FFMPEG_QUIET = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]


def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", path],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    num, den = (v.get("avg_frame_rate") or "0/1").split("/")
    fps = float(num) / float(den) if float(den) else 0.0
    return {"width": int(v["width"]), "height": int(v["height"]), "fps": fps, "codec": v["codec_name"],
            "profile": v.get("profile"), "pix_fmt": v.get("pix_fmt"),
            "video_bitrate": int(v["bit_rate"]) if v.get("bit_rate") else None,
            "nb_frames": int(v["nb_frames"]) if v.get("nb_frames") else None,
            "duration": float(j["format"].get("duration", 0)), "size_bytes": int(j["format"].get("size", 0)),
            "container": j["format"].get("format_name"),
            "audio": ({"codec": a["codec_name"], "sample_rate": int(a["sample_rate"]), "channels": a["channels"],
                       "bit_rate": int(a["bit_rate"]) if a.get("bit_rate") else None} if a else None)}


def read_frames(path, start=None, duration=None, scale_to=None):
    """Yield (Y, U, V) uint8 planes of every decoded frame. scale_to=(w,h) resamples with bicubic scaling first."""
    info = probe(path)
    w, h = scale_to or (info["width"], info["height"])
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin"]
    if start is not None:
        cmd += ["-ss", str(start)]
    cmd += ["-i", path]
    if duration is not None:
        cmd += ["-t", str(duration)]
    if scale_to:
        cmd += ["-vf", f"scale={w}:{h}:flags=bicubic"]
    cmd += ["-an", "-pix_fmt", "yuv420p", "-f", "rawvideo", "-"]
    cw, ch = (w + 1) // 2, (h + 1) // 2           # yuv420p chroma planes round up for odd sizes
    ysz, csz = w * h, cw * ch
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    n = 0
    try:
        while True:
            buf = proc.stdout.read(ysz + 2 * csz)
            if len(buf) < ysz + 2 * csz:
                break
            a = np.frombuffer(buf, dtype=np.uint8)
            n += 1
            yield (a[:ysz].reshape(h, w).copy(), a[ysz:ysz + csz].reshape(ch, cw).copy(),
                   a[ysz + csz:].reshape(ch, cw).copy())
        err = proc.stderr.read().decode(errors="replace")
        if proc.wait() != 0 and n == 0:
            raise RuntimeError("ffmpeg could not decode any frame: " + err[-400:])
    finally:
        proc.stdout.close()
        proc.stderr.close()
        proc.wait()


def write_video(frames, out_path, w, h, fps, crf=18, preset="medium", audio_src=None, audio_start=None, audio_dur=None):
    """Encode (Y,U,V) frames to H.264 mp4. Optionally copy the audio of audio_src unchanged."""
    cmd = FFMPEG_QUIET + ["-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{w}x{h}", "-r", f"{fps}", "-i", "-"]
    if audio_src:
        if audio_start is not None:
            cmd += ["-ss", str(audio_start)]
        if audio_dur is not None:
            cmd += ["-t", str(audio_dur)]
        cmd += ["-i", audio_src, "-map", "0:v", "-map", "1:a:0", "-c:a", "copy", "-shortest"]
    else:
        cmd += ["-an"]
    cmd += ["-c:v", "libx264", "-preset", preset, "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for y, u, v in frames:
            proc.stdin.write(y.tobytes()); proc.stdin.write(u.tobytes()); proc.stdin.write(v.tobytes())
        proc.stdin.close()
    except BrokenPipeError:
        pass
    err = proc.stderr.read().decode(errors="replace")
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg encode failed: " + err[-600:])
