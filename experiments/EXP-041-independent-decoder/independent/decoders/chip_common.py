"""Shared building blocks (clean-room, from CLEAN_ROOM_SPEC.md only)."""
import hashlib
import numpy as np

# ---------------- payload / CRC ----------------
def crc16_ccitt_false(bits):
    crc = 0xFFFF
    for b in bits:
        top = (crc >> 15) & 1
        crc = (crc << 1) & 0xFFFF
        if top ^ int(b):
            crc ^= 0x1021
    return crc

def payload_bits(content_id, version=1):
    head = [(version >> (3 - i)) & 1 for i in range(4)] + [(content_id >> (27 - i)) & 1 for i in range(28)]
    crc = crc16_ccitt_false(head)
    return head + [(crc >> (15 - i)) & 1 for i in range(16)]

def check_payload(bits48):
    """Return (valid, version, content_id)."""
    bits48 = [int(b) for b in bits48]
    ver = int("".join(map(str, bits48[:4])), 2)
    cid = int("".join(map(str, bits48[4:32])), 2)
    crc = int("".join(map(str, bits48[32:48])), 2)
    ok = (crc16_ccitt_false(bits48[:32]) == crc) and ver == 1
    return ok, ver, cid

# ---------------- convolutional code ----------------
G = (0o133, 0o171)

def _parity(x):
    return bin(x).count("1") & 1

def conv_encode(bits):
    state = 0
    out = []
    for b in list(bits) + [0] * 6:
        reg = (int(b) << 6) | state
        for g in G:
            out.append(_parity(reg & g))
        state = reg >> 1
    return out

# precompute trellis
_NEXT = np.zeros((64, 2), dtype=np.int64)
_OUT = np.zeros((64, 2, 2), dtype=np.int64)
for s in range(64):
    for b in range(2):
        reg = (b << 6) | s
        _NEXT[s, b] = reg >> 1
        _OUT[s, b, 0] = _parity(reg & G[0])
        _OUT[s, b, 1] = _parity(reg & G[1])

def viterbi_decode(z, nbits_total=54):
    """Soft Viterbi. z: array (108,) with z>0 <=> coded bit 1. Returns 48 payload bits
    (terminated trellis: end in state 0). Maximises correlation sum z*(2c-1)."""
    z = np.asarray(z, dtype=float).reshape(nbits_total, 2)
    NEG = -1e300
    pm = np.full(64, NEG); pm[0] = 0.0
    back = np.zeros((nbits_total, 64), dtype=np.int64)   # previous state
    inb = np.zeros((nbits_total, 64), dtype=np.int64)    # input bit
    sgn = 2.0 * _OUT - 1.0  # (64,2,2)
    for t in range(nbits_total):
        npm = np.full(64, NEG)
        nb = np.zeros(64, dtype=np.int64); ni = np.zeros(64, dtype=np.int64)
        allowed = (0, 1) if t < 48 else (0,)
        for s in range(64):
            if pm[s] <= NEG / 2:
                continue
            for b in allowed:
                ns = _NEXT[s, b]
                m = pm[s] + sgn[s, b, 0] * z[t, 0] + sgn[s, b, 1] * z[t, 1]
                if m > npm[ns]:
                    npm[ns] = m; nb[ns] = s; ni[ns] = b
        pm = npm; back[t] = nb; inb[t] = ni
    s = 0
    bits = []
    for t in range(nbits_total - 1, -1, -1):
        bits.append(int(inb[t, s]))
        s = back[t, s]
    bits = bits[::-1]
    return bits[:48]

# ---------------- video layout ----------------
POS = [(1, 3), (3, 1), (2, 2), (1, 4), (4, 1), (2, 3), (3, 2), (2, 4), (4, 2), (3, 3)]

def video_layout(key, W, H):
    seed = int.from_bytes(hashlib.sha256(f"{key}|1|layout".encode()).digest()[:8], "little")
    rng = np.random.default_rng(seed)
    nby, nbx = H // 8, W // 8
    flat = np.empty(nby * nbx, dtype=np.int16)
    flat[rng.permutation(nby * nbx)] = np.arange(nby * nbx) % 108
    bit_idx = flat.reshape(nby, nbx)
    signs = rng.choice(np.array([-1, 1], dtype=np.int8), size=(nby, nbx, 10))
    return bit_idx, signs

def dct_matrix():
    C = np.zeros((8, 8))
    for k in range(8):
        for j in range(8):
            C[k, j] = np.sqrt(1 / 8) if k == 0 else np.sqrt(2 / 8) * np.cos(np.pi * (2 * j + 1) * k / 16)
    return C

# ---------------- audio ----------------
def audio_burst(key, k, fs=48000):
    L = int(round(0.09 * fs))
    seed = int.from_bytes(hashlib.sha256(f"{key}|audio1|s{k}".encode()).digest()[:8], "little")
    x = np.random.default_rng(seed).standard_normal(L)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(L, 1.0 / fs)
    X[(f < 500) | (f > 4000)] = 0
    y = np.fft.irfft(X, L)
    return y / np.sqrt(np.mean(y ** 2))
