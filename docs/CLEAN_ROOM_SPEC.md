# CLEAN-ROOM SPECIFICATION — REELMIND CHIP signal definitions (for independent decoders)

Purpose: this document defines the **embedded signals** (payload, error-correcting code, video luma marker, audio marker) exactly, with test vectors,
so that someone who has never seen the reference code can write a decoder. It does **not** prescribe the detection method beyond a suggested baseline.
Status: written for EXP-041 (independent decoder test). It describes what the reference embedder does; it makes **no claim about any platform**.
All conventions: bit 0 is the first (most significant) element; "symbol" = +1/−1 with +1 ↔ coded bit 1.

## 1. Payload (48 bits)
`version(4) | content_id(28) | crc16(16)`, MSB first. `version = 1`. CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF, no reflection, no xorout), computed bit-serially
over the first 32 bits (version+id). A payload is **valid** iff CRC matches and version = 1.
Test vector: content_id = 123456 → bits `000100000000000111100010010000001001011001000011` (CRC = 0x9643).

## 2. Error-correcting code (108 coded symbols)
Rate-1/2 convolutional code, constraint length K=7, generators 133 and 171 (octal), 6 zero tail bits appended to the 48 payload bits (54 trellis steps → 108 coded bits).
Shift register: new input bit enters at the MSB side: `reg = (b << 6) | state` (state = previous 6 input bits, most recent in the LSB); output bit i = parity(reg & G_i) for G = (0o133, 0o171) in that order (G0 first);
next state = reg >> 1. Start state 0. Coded bits are emitted in order (g0, g1) per input bit.
Test vector: the payload above encodes to the 108 bits
`000000110111110010110000000000111001100110101000000001010000101111011100011010101011111000000101100011100111`.
Decoding: any soft-decision Viterbi (maximum correlation) is acceptable; the reference uses per-symbol statistic z with **z > 0 ⇔ coded bit 1**.

## 3. Video channel (luma only)
- Canvas W×H (multiples of 8), luma plane Y (8-bit), the marker is added in the **orthonormal 8×8 block DCT-II** domain: `C[0,j] = sqrt(1/8)`, `C[k,j] = sqrt(2/8)·cos(π(2j+1)k/16)` (k≥1),
  coefficients `X = C · B · Cᵀ` for each 8×8 block B (u = row = vertical frequency, v = column = horizontal frequency). Blocks tile the canvas from (0,0); nby = H/8, nbx = W/8.
- Positions (u,v), in this order: (1,3),(3,1),(2,2),(1,4),(4,1),(2,3),(3,2),(2,4),(4,2),(3,3); all 10 are used.
- **Key-derived layout.** `seed = int.from_bytes(sha256(f"{key}|1|layout".encode()).digest()[:8], "little")`; `rng = numpy.random.default_rng(seed)` (PCG64, numpy ≥ 1.17).
  In this exact order: (a) `flat = empty(nby*nbx, int16); flat[rng.permutation(nby*nbx)] = arange(nby*nbx) % 108; bit_idx = flat.reshape(nby, nbx)`;
  (b) `signs = rng.choice(array([-1, 1], dtype=int8), size=(nby, nbx, 10))`. (A further draw `rng.random(...)` is used only by a QIM variant and is irrelevant here.)
  `bit_idx[by,bx]` is the coded-symbol index (0..107) carried by that block; `signs[by,bx,j]` is the PN sign of position j.
  Test vectors (key `spec-test-key`): 16×16 canvas → bit_idx `[[2,3],[1,0]]`, signs `[[[1,1,-1,-1,1,-1,1,-1,-1,1],[-1,1,-1,1,1,1,-1,1,-1,1]],[[-1,1,1,-1,1,1,-1,1,-1,1],[-1,-1,-1,-1,-1,-1,-1,1,-1,1]]]`;
  128×64 canvas → sha256(bit_idx as little-endian int16 bytes, C order) = `4368c785005645137a779b6c15df08a3a7a2db2ed385dee7c2f0111a198a56ca`,
  sha256(signs as int8 bytes, C order) = `dfd0d96561971c632e3141c18a7c530b1e34dd2ac26a502135405fc450ce51ae`, and `bit_idx[0,:8] = [83,87,11,99,6,31,105,70]`.
- **Embedding** (reference): for every block and position j: `X[u_j,v_j] += α · g · (2·c_k − 1) · signs[by,bx,j]` where c_k is coded bit k = bit_idx[by,bx],
  α = strength (typically 4–8 DCT units), g = block gain = clip(std(block pixels)/6, floor, 2.0) (floor 0.05 in the experiments), same pattern in every frame (static). Result inverse-transformed, rounded and clipped to 0..255.
- **Received video** may have been re-encoded, rescaled (bring it back to the canvas size with any reasonable resampler before decoding), or lightly cropped/edited; chroma and audio are irrelevant.
- **Suggested baseline detector** (reference): for each frame and block, `s = Σ_j signs[by,bx,j] · X[u_j,v_j]`; per symbol k: `S_k = Σ s` over all blocks with bit_idx = k and all frames, `Q_k = Σ s²`;
  `z_k = S_k / sqrt(Q_k)`; Viterbi-decode with soft input; accept iff payload valid. (Other statistics are allowed; the test is whether the content id is recovered.)

## 4. Audio channel (v1 signal; mono, any sample rate fs, tested at 48 000 Hz)
- L = round(0.09·fs) samples per symbol (4320 at 48 kHz). The layout is 8 preamble symbols (all +1) followed by the 108 coded symbols (±1): 116 symbols, 501 120 samples = 10.44 s at 48 kHz.
- **Burst for symbol index k (0..115)**: `seed_k = int.from_bytes(sha256(f"{key}|audio1|s{k}".encode()).digest()[:8], "little")`; `x = default_rng(seed_k).standard_normal(L)`;
  `X = rfft(x)`; zero all bins with frequency (rfftfreq(L, 1/fs)) < 500 Hz or > 4000 Hz; `y = irfft(X, L)`; `burst_k = y / sqrt(mean(y²))` (unit RMS).
  Test vectors (key `spec-test-key`, L = 4320, fs = 48 000): `burst_0[:6] = [0.259076436, 0.603694313, 1.010133291, 1.397783129, 1.675534125, 1.763644451]`,
  `burst_9[:6] = [-0.965111251, -0.584055816, -0.051746086, 0.502879965, 0.936674132, 1.12616591]`.
- **Embedding** (reference): `w = concat_k( symbol_k · burst_k )`; envelope `env[n] = max(localRMS50ms(host)[n], 0.1·globalRMS(host) + 1e-6)` where localRMS50ms is the centred moving RMS over 0.05 s;
  `marked = host + 10^(level_dB/20) · env · w`, level_dB typically −26 … −44. The layout starts at some offset (≈ 0 s, unknown to the decoder up to ±2 s) and may be repeated back to back (the decoder may combine repeats).
- The received audio may be re-encoded (AAC, MP3, Opus), delayed by codec priming, mixed down, or noisy. Detection method is the implementer's choice (e.g. find the preamble by cross-correlation, then correlate each of the 108 symbol slots with burst_{8+k}, normalise, decode, accept iff payload valid).
