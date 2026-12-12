import sys, hashlib, numpy as np
sys.path.insert(0, "/tmp/indep/decoders")
from chip_common import *

bits = payload_bits(123456)
exp = "000100000000000111100010010000001001011001000011"
print("payload", "".join(map(str, bits)) == exp, hex(crc16_ccitt_false(bits[:32])))
cb = conv_encode(bits)
expc = "000000110111110010110000000000111001100110101000000001010000101111011100011010101011111000000101100011100111"
print("conv", "".join(map(str, cb)) == expc, len(cb))
z = np.array(cb) * 2.0 - 1
dec = viterbi_decode(z)
print("viterbi roundtrip", dec == bits, check_payload(dec))
# noisy
rng = np.random.default_rng(1)
ok = 0
for _ in range(200):
    zz = z + rng.normal(0, 1.0, 108)
    ok += viterbi_decode(zz) == bits
print("viterbi noisy sigma=1 success", ok, "/200")

bi, sg = video_layout("spec-test-key", 16, 16)
print("bit_idx16", bi.tolist() == [[2, 3], [1, 0]], bi.tolist())
es = [[[1,1,-1,-1,1,-1,1,-1,-1,1],[-1,1,-1,1,1,1,-1,1,-1,1]],[[-1,1,1,-1,1,1,-1,1,-1,1],[-1,-1,-1,-1,-1,-1,-1,1,-1,1]]]
print("signs16", sg.tolist() == es)
bi, sg = video_layout("spec-test-key", 128, 64)
print("bit_idx128x64 sha", hashlib.sha256(bi.astype('<i2').tobytes()).hexdigest() == "4368c785005645137a779b6c15df08a3a7a2db2ed385dee7c2f0111a198a56ca")
print("signs sha", hashlib.sha256(sg.astype(np.int8).tobytes()).hexdigest() == "dfd0d96561971c632e3141c18a7c530b1e34dd2ac26a502135405fc450ce51ae")
print("bit_idx[0,:8]", bi[0, :8].tolist(), bi[0, :8].tolist() == [83, 87, 11, 99, 6, 31, 105, 70])
b0 = audio_burst("spec-test-key", 0); b9 = audio_burst("spec-test-key", 9)
print("burst0", np.allclose(b0[:6], [0.259076436, 0.603694313, 1.010133291, 1.397783129, 1.675534125, 1.763644451], atol=1e-6), b0[:6])
print("burst9", np.allclose(b9[:6], [-0.965111251, -0.584055816, -0.051746086, 0.502879965, 0.936674132, 1.12616591], atol=1e-6), b9[:6])
print(len(b0))
C = dct_matrix(); print("DCT orthonormal", np.allclose(C @ C.T, np.eye(8)))
