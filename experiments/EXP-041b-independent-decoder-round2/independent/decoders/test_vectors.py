import hashlib, sys
import numpy as np
sys.path.insert(0, "/tmp/indep2/decoders")
from common import *

ok_all = True
def chk(name, cond):
    global ok_all
    print(("PASS " if cond else "FAIL ") + name)
    ok_all &= bool(cond)

# 1. payload
p = make_payload(123456)
s = "".join(map(str, p))
chk("payload bits", s == "000100000000000111100010010000001001011001000011")
chk("crc 0x9643", crc16_ccitt_false(p[:32]) == 0x9643)
chk("check_payload", check_payload(p) == (True, 1, 123456))
# 2. conv
c = "".join(map(str, encode_payload(p)))
chk("conv code", c == "000000110111110010110000000000111001100110101000000001010000101111011100011010101011111000000101100011100111")
chk("conv len 108", len(c) == 108)
z = np.array([2 * int(x) - 1 for x in c], dtype=float)
ok, ver, cid, bits = decode_symbols(z)
chk("viterbi roundtrip", ok and cid == 123456 and bits == p)
rng = np.random.default_rng(0)
zn = z + rng.normal(0, 0.9, 108)
ok, ver, cid, bits = decode_symbols(zn)
chk("viterbi noisy roundtrip (sigma .9)", ok and cid == 123456)
# 3. layout
bi, sg = layout("spec-test-key", 2, 2)
chk("layout 16x16 bit_idx", bi.tolist() == [[2, 3], [1, 0]])
chk("layout 16x16 signs", sg.tolist() == [[[1,1,-1,-1,1,-1,1,-1,-1,1],[-1,1,-1,1,1,1,-1,1,-1,1]],[[-1,1,1,-1,1,1,-1,1,-1,1],[-1,-1,-1,-1,-1,-1,-1,1,-1,1]]])
bi, sg = layout("spec-test-key", 8, 16)
chk("layout 128x64 bit_idx sha", hashlib.sha256(bi.astype('<i2').tobytes()).hexdigest() == "4368c785005645137a779b6c15df08a3a7a2db2ed385dee7c2f0111a198a56ca")
chk("layout 128x64 signs sha", hashlib.sha256(sg.astype(np.int8).tobytes()).hexdigest() == "dfd0d96561971c632e3141c18a7c530b1e34dd2ac26a502135405fc450ce51ae")
chk("layout 128x64 bit_idx[0,:8]", bi[0, :8].tolist() == [83, 87, 11, 99, 6, 31, 105, 70])
# DCT sanity
C = dct_matrix()
chk("C C^T = I", np.allclose(C @ C.T, np.eye(8)))
chk("X00 const 100 = 800", abs((C @ np.full((8, 8), 100.0) @ C.T)[0, 0] - 800) < 1e-9)
# 4. audio
b0 = burst("spec-test-key", 0, 4320, 48000)
b9 = burst("spec-test-key", 9, 4320, 48000)
e0 = [0.259076436, 0.603694313, 1.010133291, 1.397783129, 1.675534125, 1.763644451]
e9 = [-0.965111251, -0.584055816, -0.051746086, 0.502879965, 0.936674132, 1.12616591]
chk("burst_0", np.allclose(b0[:6], e0, atol=1e-8))
chk("burst_9", np.allclose(b9[:6], e9, atol=1e-8))
print("b0", b0[:6]); print("b9", b9[:6])
print("ALL OK" if ok_all else "SOME FAILED")
