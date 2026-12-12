"""Rate-1/2, constraint-length-7 convolutional code (generators 133, 171 octal) with zero-tail termination and a
soft-decision Viterbi decoder (correlation metric). Pure numpy. Input to decode_soft: one real value per coded bit,
positive favours bit 0 and negative favours bit 1 (e.g. the detector's per-bit z statistic with the sign flipped
by the embedding convention); only the sign and relative magnitude matter."""
import numpy as np

K = 7
G = (0o133, 0o171)
NS = 1 << (K - 1)


def coded_len(n_info):
    return 2 * (n_info + K - 1)


def _parity(x):
    x ^= x >> 4; x ^= x >> 2; x ^= x >> 1
    return x & 1


# transition tables: state = last K-1 input bits (most recent in LSB); register = (input<<(K-1)) | state
_OUT = np.zeros((NS, 2, 2), dtype=np.int8)
_NEXT = np.zeros((NS, 2), dtype=np.int32)
for s in range(NS):
    for b in (0, 1):
        reg = (b << (K - 1)) | s
        _OUT[s, b] = [_parity(reg & g) for g in G]
        _NEXT[s, b] = reg >> 1


def encode(info):
    info = np.asarray(info, dtype=np.int8)
    bits = np.concatenate([info, np.zeros(K - 1, dtype=np.int8)])
    s, out = 0, []
    for b in bits:
        out.extend(_OUT[s, b]); s = _NEXT[s, b]
    return np.array(out, dtype=np.int8)


def decode_soft(soft):
    """Maximum-correlation Viterbi decode. Returns the information bits (tail removed)."""
    soft = np.asarray(soft, dtype=np.float64).reshape(-1, 2)
    T = soft.shape[0]
    metric = np.full(NS, -1e18); metric[0] = 0.0
    back = np.zeros((T, NS), dtype=np.int32); inp = np.zeros((T, NS), dtype=np.int8)
    sym = 1.0 - 2.0 * _OUT.astype(np.float64)                 # (NS,2,2): +1 for coded 0, -1 for coded 1
    for t in range(T):
        branch = sym[:, :, 0] * soft[t, 0] + sym[:, :, 1] * soft[t, 1]          # (NS,2)
        cand = metric[:, None] + branch
        new = np.full(NS, -1e18); bp = np.zeros(NS, dtype=np.int32); bi = np.zeros(NS, dtype=np.int8)
        for b in (0, 1):
            ns = _NEXT[:, b]
            for s in range(NS):                              # NS=64: small loop
                if cand[s, b] > new[ns[s]]:
                    new[ns[s]], bp[ns[s]], bi[ns[s]] = cand[s, b], s, b
        metric, back[t], inp[t] = new, bp, bi
    s, bits = 0, []                                          # zero-tail: terminate in state 0
    for t in range(T - 1, -1, -1):
        bits.append(inp[t, s]); s = back[t, s]
    return np.array(bits[::-1][: T - (K - 1)], dtype=np.int8)
