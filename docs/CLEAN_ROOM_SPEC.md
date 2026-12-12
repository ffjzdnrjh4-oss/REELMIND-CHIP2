# CLEAN-ROOM SPECIFICATION — REELMIND CHIP signal definitions (for independent decoders)

Purpose: this document defines the **embedded signals** (payload, error-correcting code, video luma marker, audio marker) exactly, with test vectors,
so that someone who has never seen the reference code can write a decoder. It does **not** prescribe the detection method beyond a suggested baseline.
Status: revision 2.1 (written for EXP-041; revised after the first clean-room implementer's report (§5) and the second one's (§6)). Revision 1 was the text the first implementer worked from; revision 2 the second. It describes what the reference embedder does; it makes **no claim about any platform**.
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

## 5. Revision 2 — clarifications and known gaps (from the EXP-041 implementer's report; each item verified against the reference code)
Revision 1 passed every numeric test vector, so none of the items below is a discovered *error*; they are omissions that an implementer had to guess.

**Video**
- **Axes.** `u` = row index (vertical frequency), `v` = column index (horizontal frequency); `X[u,v]` is element row u, column v of `C·B·Cᵀ`. `signs[by,bx,j]` pairs with position j of the list in §3. (The implementer had to confirm this by decoding real files: there is no embed-level test vector.)
- **Luma range.** The marker is added to the *raw 8-bit Y code values* as stored in the (limited-range, yuv420p) stream; no range conversion is applied anywhere. α is in these code units. Decode from the raw Y plane (`ffmpeg … -pix_fmt yuv420p -f rawvideo`, take the first W·H bytes of each frame).
- **Block gain g.** g = clip(std(block pixels *before* embedding, this frame)/6, floor, 2.0). A decoder cannot know g exactly (it is computed from the unmarked host, per frame); it can only be estimated from the received block, so statistics that depend on it are approximations. The baseline detector in §3 does not need g.
- **Calibration of z.** For a static or low-motion video the per-frame statistics are strongly correlated across frames, so z computed over all frames has a null rms that grows like sqrt(frames) (observed 1.2–6.2 per file). **Never threshold z with a fixed constant.** The acceptance criterion in this experiment is CRC-16 + version = 1 (about 2⁻²⁰ ≈ 1e-6 false-accept chance per decoded hypothesis; ~1000 hypotheses in the implementer's crop search raise that to ~1e-3 per file); for closed-set decoding use a per-file null from decoy keys (reference: `decode_closed_set`).
- **Crop / shift.** There is no normative crop convention. The reference geometry stage (geometry.py) estimates an affine map x' = A·x + t from a key-derived pilot constellation and resamples to the canvas; without pilots a decoder must search the 8×8 pixel phase and block offset itself (the implementer's fallback searched ~1000 hypotheses on frame-averaged luma; it was never needed on this test set).
- **Canvas.** W and H are multiples of 8; behaviour for other sizes is not specified here (every canvas in the test set was a multiple of 8; whether the reference handles other sizes was not verified for this revision). Received files at another resolution must be resampled to the canvas (any reasonable resampler worked: bicubic).
- **Viterbi termination.** The 6 tail bits are zero, so a decoder should force the final state to 0 (and forbid input 1 in the last 6 steps). A decoder that does not is somewhat weaker; both give the same result at high SNR.
- **No DCT test vector** in revision 1. Cross-check: the orthonormal matrix satisfies C·Cᵀ = I; `X[0,0]` of a constant block of value 100 equals 800.

**Audio**
- **Symbol sign.** Symbol 8+k carries coded bit k with +1 ↔ bit 1 (§header); the 8 preamble symbols are +1 and precede the data symbols. Test vectors for burst_0 and burst_9 are given, but there is **no end-to-end audio vector**; the sign convention was confirmed only by decoding real files.
- **Band edges** are inclusive: keep bins with 500 Hz ≤ f ≤ 4000 Hz (exactly 500.0 and 4000.0 exist for L = 4320 at 48 kHz).
- **Envelope (embedder side, for decoders that invert it).** `localRMS(x)[n] = sqrt(mean(x[i0:i1]²))` with `i0 = max(n − W//2, 0)`, `i1 = min(n + W//2, N)`, `W = int(0.05·fs)` (2400 at 48 kHz), averaged over the *actual* number of samples in the clipped window; computed on the host segment that the layout covers. The floor is `0.1·rms(entire host signal) + 1e-6`. `level_dB` is relative to this envelope, i.e. to the local host RMS.
- **Offsets and repeats.** The layout starts at a non-negative sample offset `start` (reference range 0 … a few seconds; unknown to the decoder). Repeats (v2 embedder) are exactly back-to-back copies with the same seeds and symbols, period 116·L = 501 120 samples, and only *complete* repeats are written (never truncated). A received file may lose the beginning (cut/trim): symbols that fall before sample 0 are simply lost (no wrap), and the decoder can then either use a later repeat or ignore the missing slots (set z = 0 for them). **Every marked audio file in the EXP-041 test set started at sample 0 and had exactly one copy**, so this part of the spec was not exercised blind; the implementer tested it only on its own synthetic embeds.
- **Detection difficulty.** Plain cross-correlation with the 8-symbol preamble is marginal after band-limiting alone (5 of 8 files at 6–10σ, three files without the true lag as top peak). Normalising the received signal by its local RMS (50 ms, same floor) and whitening its long-term spectrum (the marker is white in 0.5–4 kHz, hosts are not) raised the true-lag peak to 11.7–30.9σ on all 8 files. The reference v2 detector uses whitened STFT cross-correlation and a non-coherent search over the 108 data slots (works with the preamble missing; in EXP-036 it decoded 26/35 codec-panel cells at −50 dB, 26/30 when the noise-like host is excluded).
- **Time-scale.** Tempo changes (atempo, speed edits) break symbol timing and are not handled by either decoder (open limit).

**Not covered by this specification** (and therefore not verified by EXP-041): the geometry/pilot constellation of §3 extensions, closed-set (codebook) acceptance rules, joint audio+video fusion, and the key-derivation primitive itself (the implementer used the spec's sha256 + numpy PCG64 recipe, which the test vectors pin down).

## 6. Revision 2.1 — further clarifications (from the second, blinded clean-room round, EXP-041b; checked against the reference code and the test-set builder)
- **Canvas order.** "W×H" always means width × height; the `128×64` layout vector is W = 128, H = 64 (nby = 8, nbx = 16).
- **Audio start range, trimmed files.** §4's "±2 s" is the range the *reference* detector searches; a received file can also have lost the **beginning** of the layout (a trim/cut after marking): the layout then starts at a negative sample index and its first symbols (including the preamble) are missing. The independent decoder handled this by scanning every start position in (−116·L, N), dropping windows that fall outside the file, and decoding from the complete later copy (EXP-041b files A13, A23: first 2.5 s of copy 1 lost, copy 2 intact). The reference v2 detector could not at the time (its lag search was ≥ 0 and within ±2 s of the expected start); **since EXP-044 the reference default searches up to 12 s (`audio_v2.MAX_LAG_S`) and recovers such files (trimmed cells 96/96 vs 0/96 for the old window)**; the reference still starts every layout candidate at a non-negative lag, i.e. it relies on a complete later copy.
- **Number of repeats.** The embedder writes exactly `repeats` complete back-to-back copies (the CLI chooses `max_repeats` = as many as fit, capped at 4; the EXP-041b test files use 2). A decoder should not assume a particular count: decide per copy from the data (per-copy energy), as the second implementer did.
- **Frames.** All decoded frames are used with equal weight; after a frame-rate change duplicated/dropped frames are not compensated (the marker is static, so this is harmless for the baseline statistic).
- **Resampling.** ffmpeg swscale bicubic to the manifest canvas worked on every rescaled file in both rounds; other swscale flags were not needed (7 alternatives tried on a non-detected file changed nothing).
- **Codec priming.** With ffmpeg 6.1.1 the decoded AAC, MP3, Opus and WAV files showed no residual delay beyond the layout offset (peaks within ±2 samples), but a decoder should still scan lags.
- **Level limits.** The usable audio range is narrower than "−26 … −44 dB" for a naive decoder: the second implementer decoded a −44 dB AAC 64 k file (EXP-041b A21, peak 28σ) with a non-coherent whole-layout scan, while its own synthetic −44 dB AAC test failed — host dependent. "Not detected" never proves the absence of a very weak marker.
