"""Shared primitives for the clean-room decoders (numpy only)."""
import hashlib
import numpy as np

# ---------------------------------------------------------------- payload
def crc16_ccitt_false(bits):
    crc = 0xFFFF
    for b in bits:
        top = (crc >> 15) & 1
        crc = (crc << 1) & 0xFFFF
        if top ^ int(b):
            crc ^= 0x1021
    return crc


def int_to_bits(v, n):
    return [(v >> (n - 1 - i)) & 1 for i in range(n)]


def make_payload(content_id, version=1):
    head = int_to_bits(version, 4) + int_to_bits(content_id, 28)
    crc = crc16_ccitt_false(head)
    return head + int_to_bits(crc, 16)


def check_payload(bits48):
    """Return (valid, version, content_id)."""
    bits48 = [int(b) for b in bits48]
    head = bits48[:32]
    crc = 0
    for b in bits48[32:]:
        crc = (crc << 1) | b
    ver = 0
    for b in bits48[:4]:
        ver = (ver << 1) | b
    cid = 0
    for b in bits48[4:32]:
        cid = (cid << 1) | b
    ok = (crc16_ccitt_false(head) == crc) and ver == 1
    return ok, ver, cid


# ---------------------------------------------------------------- conv code
G0, G1 = 0o133, 0o171


def _parity(x):
    return bin(x).count("1") & 1


def conv_encode(bits):
    state = 0
    out = []
    for b in bits:
        reg = (int(b) << 6) | state
        out.append(_parity(reg & G0))
        out.append(_parity(reg & G1))
        state = reg >> 1
    return out


def encode_payload(bits48):
    return conv_encode(list(bits48) + [0] * 6)


# trellis tables
_NS = np.zeros((64, 2), dtype=np.int64)
_OUT = np.zeros((64, 2, 2), dtype=np.int64)  # [state, input, which]
for _s in range(64):
    for _b in range(2):
        _reg = (_b << 6) | _s
        _NS[_s, _b] = _reg >> 1
        _OUT[_s, _b, 0] = _parity(_reg & G0)
        _OUT[_s, _b, 1] = _parity(_reg & G1)


def viterbi_decode(z, terminated=True):
    """Soft-decision Viterbi. z: array of 108 statistics, z>0 <=> coded bit 1.
    Maximises sum z_i * (2c_i-1). Returns 48 info bits (tail dropped)."""
    z = np.asarray(z, dtype=np.float64)
    n = len(z) // 2
    NEG = -1e300
    metric = np.full(64, NEG)
    metric[0] = 0.0
    back = np.zeros((n, 64), dtype=np.int8)      # input bit chosen
    prev = np.zeros((n, 64), dtype=np.int64)     # previous state
    for t in range(n):
        new = np.full(64, NEG)
        bp = np.zeros(64, dtype=np.int64)
        bb = np.zeros(64, dtype=np.int8)
        for b in (0, 1):
            if terminated and t >= n - 6 and b == 1:
                continue
            s = np.arange(64)
            ns = _NS[s, b]
            sym0 = 2 * _OUT[s, b, 0] - 1
            sym1 = 2 * _OUT[s, b, 1] - 1
            cand = metric + z[2 * t] * sym0 + z[2 * t + 1] * sym1
            for st in range(64):
                if cand[st] > new[ns[st]]:
                    new[ns[st]] = cand[st]
                    bp[ns[st]] = st
                    bb[ns[st]] = b
        metric = new
        back[t] = bb
        prev[t] = bp
    state = 0 if terminated else int(np.argmax(metric))
    bits = [0] * n
    for t in range(n - 1, -1, -1):
        bits[t] = int(back[t, state])
        state = int(prev[t, state])
    return bits[:48]


def decode_symbols(z, terminated=True):
    """z (108,) -> (valid, version, content_id, bits)"""
    bits = viterbi_decode(z, terminated)
    ok, ver, cid = check_payload(bits)
    return ok, ver, cid, bits


# ---------------------------------------------------------------- video layout
def layout(key, nby, nbx):
    seed = int.from_bytes(hashlib.sha256(f"{key}|1|layout".encode()).digest()[:8], "little")
    rng = np.random.default_rng(seed)
    n = nby * nbx
    flat = np.empty(n, dtype=np.int16)
    flat[rng.permutation(n)] = np.arange(n) % 108
    bit_idx = flat.reshape(nby, nbx)
    signs = rng.choice(np.array([-1, 1], dtype=np.int8), size=(nby, nbx, 10))
    return bit_idx, signs


def dct_matrix():
    C = np.zeros((8, 8))
    for k in range(8):
        for j in range(8):
            if k == 0:
                C[k, j] = np.sqrt(1 / 8)
            else:
                C[k, j] = np.sqrt(2 / 8) * np.cos(np.pi * (2 * j + 1) * k / 16)
    return C


POSITIONS = [(1, 3), (3, 1), (2, 2), (1, 4), (4, 1), (2, 3), (3, 2), (2, 4), (4, 2), (3, 3)]


# ---------------------------------------------------------------- audio
def burst(key, k, L, fs):
    seed = int.from_bytes(hashlib.sha256(f"{key}|audio1|s{k}".encode()).digest()[:8], "little")
    x = np.random.default_rng(seed).standard_normal(L)
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(L, 1.0 / fs)
    X[(f < 500.0) | (f > 4000.0)] = 0
    y = np.fft.irfft(X, L)
    return y / np.sqrt(np.mean(y ** 2))
