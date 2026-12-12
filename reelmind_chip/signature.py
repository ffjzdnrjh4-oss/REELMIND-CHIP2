"""Content signature (Architecture C prototype): compact visual and audio fingerprints used to (a) identify a piece of
content independently of the watermark and (b) derive the 28-bit content id carried by the marker.
Visual: per-sample-frame 63-bit DCT hash (32x32 luma box-downsample, low 8x8 DCT block without DC, bit = coefficient > median).
Audio: Haar-style spectral-difference fingerprint over 8 kHz mono (32-bit words, Philips-style).
Pure numpy + ffmpeg. Similarity is a mean Hamming distance on aligned samples; it is NOT cryptographic."""
import hashlib, subprocess
import numpy as np

_N = 32


def _dct_matrix(n=_N):
    k = np.arange(n)[:, None]; i = np.arange(n)[None, :]
    m = np.cos(np.pi * (2 * i + 1) * k / (2 * n)) * np.sqrt(2.0 / n)
    m[0] /= np.sqrt(2.0)
    return m


_D = _dct_matrix()


def frame_hash(y):
    """y: 2-D uint8/float luma -> 63-bit uint8 vector."""
    h, w = y.shape
    hh, ww = h // _N * _N, w // _N * _N
    small = y[:hh, :ww].astype(np.float64).reshape(_N, hh // _N, _N, ww // _N).mean(axis=(1, 3))
    c = (_D @ small @ _D.T)[:8, :8].ravel()[1:]
    return (c > np.median(c)).astype(np.uint8)


def video_signature(frames, fps, every_s=0.5):
    """frames: iterable of luma planes; samples one frame every `every_s` seconds. Returns (n,63) uint8."""
    step = max(1, int(round(fps * every_s)))
    return np.array([frame_hash(y) for i, y in enumerate(frames) if i % step == 0], dtype=np.uint8)


def hamming_mean(a, b):
    n = min(len(a), len(b))
    if n == 0:
        return 1.0
    return float(np.mean(a[:n] != b[:n]))


def audio_pcm(path, start=None, duration=None, sr=8000):
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin"]
    if start is not None: cmd += ["-ss", str(start)]
    cmd += ["-i", path]
    if duration is not None: cmd += ["-t", str(duration)]
    cmd += ["-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, dtype=np.float32).astype(np.float64)


def audio_fingerprint(x, sr=8000, frame=512, hop=256, nb=33):
    """x: mono samples -> (T,32) uint8 bit matrix. Energies in 33 log-spaced bands 300-3000 Hz; bit = sign of
    (E[t,b]-E[t,b+1]) - (E[t-1,b]-E[t-1,b+1])."""
    if len(x) < frame + 2 * hop:
        return np.zeros((0, nb - 1), dtype=np.uint8)
    win = np.hanning(frame)
    idx = np.arange(0, len(x) - frame, hop)
    spec = np.abs(np.fft.rfft(np.stack([x[i:i + frame] * win for i in idx]), axis=1)) ** 2
    freqs = np.fft.rfftfreq(frame, 1.0 / sr)
    edges = np.geomspace(300, 3000, nb + 1)
    E = np.stack([spec[:, (freqs >= edges[b]) & (freqs < edges[b + 1])].sum(axis=1) for b in range(nb)], axis=1)
    d = E[:, :-1] - E[:, 1:]
    bits = ((d[1:] - d[:-1]) > 0).astype(np.uint8)
    return bits


def audio_distance(a, b):
    n = min(len(a), len(b))
    return 1.0 if n == 0 else float(np.mean(a[:n] != b[:n]))


def content_id28(vsig):
    """Derive a 28-bit id from a visual signature by hashing the coarse (quantised) hash bits. Use only as a pointer
    into a registry: robustness of the id under transcoding is limited by bit flips of the underlying hash."""
    h = hashlib.sha256(np.packbits(vsig.ravel()).tobytes()).digest()
    return int.from_bytes(h[:4], "big") >> 4
