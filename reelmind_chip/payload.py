"""Payload schema v1 (48 bits): 4-bit version | 28-bit content id | 16-bit CRC-16/CCITT-FALSE over the first 32 bits.
The CRC is an integrity/detection check, not error correction; error resilience comes from spreading each bit over
thousands of blocks (see MARKER_SPECIFICATION.md)."""
import numpy as np

VERSION = 1
NBITS = 48
ID_BITS = 28


def crc16(bits):
    crc = 0xFFFF
    for b in bits:
        top = ((crc >> 15) & 1) ^ int(b)
        crc = (crc << 1) & 0xFFFF
        if top:
            crc ^= 0x1021
    return crc


def _int_to_bits(v, n):
    return np.array([(v >> (n - 1 - i)) & 1 for i in range(n)], dtype=np.int8)


def _bits_to_int(bits):
    v = 0
    for b in bits:
        v = (v << 1) | int(b)
    return v


def pack(content_id, version=VERSION):
    if not (0 <= content_id < (1 << ID_BITS)):
        raise ValueError("content_id must fit in 28 bits")
    head = np.concatenate([_int_to_bits(version, 4), _int_to_bits(content_id, ID_BITS)])
    return np.concatenate([head, _int_to_bits(crc16(head), 16)])


def unpack(bits):
    bits = np.asarray(bits, dtype=np.int8)
    if bits.shape != (NBITS,):
        raise ValueError("expected 48 bits")
    head = bits[:32]
    return {"version": _bits_to_int(head[:4]), "content_id": _bits_to_int(head[4:32]),
            "crc_ok": crc16(head) == _bits_to_int(bits[32:])}
