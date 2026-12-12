# EXP-041 independent (clean-room) implementer report

Inputs used: only `/tmp/indep/CLEAN_ROOM_SPEC.md` and `/tmp/indep/testset/*` (media + manifest.json).
Tools: Python 3, numpy 2.5.3, ffmpeg/ffprobe 6.1. No other packages, no network, no project code.
I did not read, list or open any of the forbidden paths, and saw no reference-implementation content.
Everything is in `/tmp/indep/decoders/`; results in `/tmp/indep/results.json`.

## 1. What I implemented

Shared (`chip_common.py`): CRC-16/CCITT-FALSE (bit-serial), payload builder/validator, K=7 (133,171) encoder,
soft-decision Viterbi (64 states, 54 steps, tail inputs forced to 0, ends in state 0), video layout derivation
(sha256 -> PCG64 -> permutation + signs), orthonormal 8x8 DCT matrix, audio burst generator.

**Video decoder** (`video_decoder.py FILE KEY W H`)
1. ffmpeg -> raw yuv420p, Y plane only (avoids any gray/range conversion); if the file size differs from the canvas it is
   rescaled to W x H (bicubic first, lanczos as a 2nd attempt).
2. Per frame: block DCT at the 10 positions; layout from the key.
3. Four statistics, each producing z (108): `baseline` (the spec's S/sqrt(Q)), `cos` (per-block s/||X||, then S/sqrt(Q)),
   and `tavg_cos` / `tavg_base` (same on the frame-averaged coefficients). Soft Viterbi, accept iff CRC ok and version==1;
   first valid payload wins. In this test set the plain `baseline` was sufficient for all 12 detections.
4. Fallback (only if nothing valid): crop search on frame-averaged luma over 8x8 pixel phases x block offsets 0..3
   (top-left crop up to ~31 px), `cos` statistic (~1000 extra hypotheses; false-accept risk ~1e-3 per unmarked file via the
   20-bit CRC/version check). Verified on a synthetic crop of V07 (crop (5,11) recovered correctly, valid CRC).

**Audio decoder** (`audio_decoder.py FILE KEY [fs]`)
1. ffmpeg -> mono f32 @ 48 kHz.
2. Pre-processing: FFT band-pass 500-4000 Hz; long-term spectral whitening (STFT, 4096/50% hann, each bin divided by the
   file-average magnitude spectrum smoothed over +-9 bins); then division by local RMS (50 ms, floor 0.1 x global RMS).
3. Sync: FFT cross-correlation with the 8-burst preamble (burst_0..7), top-4 positive peaks, each tried as "first preamble"
   and as "preamble of the next repeat" (start = p - 116L). Fallback: non-coherent sign-agnostic sync
   M(s) = sum_k <y[s+(8+k)L ...], burst_{8+k}>^2 over the 108 data slots, s in [-3.5 s, +4.5 s] (works when the preamble is cut off).
4. Despread z_k = <slot, burst_{8+k}>/sqrt(L); with or without summing complete repeats (period 116 L); Viterbi; accept iff CRC+version.
   Other pre-processing variants (env only, env+whiten) are tried if the first fails.
5. Self-test with my own embedder written from spec sec. 4 (synthetic host, AAC/MP3/WAV): offsets 0, +1.7, -1.0, -1.3 (with repeat),
   -2.0 (with repeat), -0.5 (WAV, repeat) at -34/-30 dB all decoded correctly; failed (as expected for my synthetic host) at -40 dB MP3 64k and -44 dB AAC 64k.

## 2. Spec test vectors checked (`verify_vectors.py`) - ALL MATCHED, no spec error found in any vector

| Vector | Result |
|---|---|
| Payload bits for content_id 123456, CRC 0x9643 | match |
| 108 coded bits for that payload | match |
| Viterbi round trip on noiseless coded bits -> valid payload | ok |
| 16x16 layout (key `spec-test-key`): bit_idx and signs | match |
| 128x64: sha256(bit_idx int16 LE), sha256(signs int8), bit_idx[0,:8] | all match |
| audio burst_0[:6], burst_9[:6] (L=4320, fs=48000), atol 1e-6 | match |
| (own check) DCT matrix orthonormal | yes |

## 3. Ambiguities / omissions / possible errors found in the spec (main product)

No test vector disagreed with the text. Everything below is an ambiguity or omission, ordered roughly by importance.

1. **No end-to-end vector for either channel.** There is no numeric test for the 8x8 DCT (e.g. one block -> X) and none for a full
   embed (tiny canvas + key + id -> expected pixels), nor for the audio (key + id -> first samples of `w`). Consequently the following
   could only be confirmed by successfully decoding the real files, not by a vector:
   (a) u = vertical = row index, v = horizontal = column index (a u/v transpose would silently misassign signs[j]);
   (b) audio symbol 8+k carries coded bit k with +1 <-> bit 1 (sec. 4 never restates the sign convention, it is only in the header line);
   (c) the 8 preamble symbols are +1 and precede the 108 coded symbols (stated, but untested).
2. **Audio offset statement vs. what the test set contains.** The spec says the start is "unknown to the decoder up to +-2 s". In the
   test set every marked audio file starts at exactly sample 0 (after ffmpeg decoding, including the MP3 whose container start_time is 0.023 s).
   Not specified: what happens for a negative offset (leading symbols cut: are the missing symbols simply lost, or is the layout
   wrapped?), whether repeats are exactly periodic with period 116 L with no gap, whether repeats use identical seeds/symbols, and whether
   the last repeat is truncated. I assumed: exact period 116 L, identical content, truncated at EOF.
3. **Block gain g is not fully defined for decoding.** `g = clip(std(block pixels)/6, floor, 2.0)`: std of the *original* (pre-embedding) block is
   implied but not stated; the decoder cannot know it. Harmless for the baseline detector; matters for any SNR-weighted detector.
   I tried weighting by g/(local energy) - it did not help (see 5).
4. **"Luma plane Y (8-bit)": range not specified** (limited 16-235 as in yuv420p H.264, or full 0-255). Affects the effective alpha by 255/219 = 1.16.
   I decode the raw Y plane without range conversion; harmless with normalised statistics.
5. **Baseline statistic has no calibrated null distribution for static video.** z_k = S_k/sqrt(Q_k) sums over all frames; because the marker AND the
   content are static, the per-frame values are strongly correlated, so |z| for an unmarked file scales like sqrt(#frames)
   (V14, wrong key: z-rms 6.2 over 90 frames, but 1.0 when computed on time-averaged coefficients). The spec only needs CRC acceptance, so this is not an error,
   but a spec user might be tempted to threshold z.
6. **Audio: plain cross-correlation is marginal at the lower levels.** Spec suggests "find the preamble by cross-correlation". With band-pass only
   (no whitening / no loudness normalisation) the preamble peak at the true lag was 6.4-10.5 sigma for 5 of the 8 marked files (A01, A03, A04, A06, A08) and not even the top peak for A02, A05, A07; adding local-RMS
   normalisation gave 4.4-17.8 sigma at the true lag for all 8 (A08 only 4.4, i.e. noise-peak level); adding long-term spectral whitening on top gave 11.7-30.9 sigma on all 8. A note that the host spectrum must be equalised (the marker is white in 0.5-4 kHz, hosts are not)
   would help implementers. The 8-symbol preamble (0.72 s) is also much weaker evidence than the 108 data slots; the data-slot non-coherent sync was more sensitive on my synthetic tests.
7. **Band edges:** "zero bins with frequency < 500 Hz or > 4000 Hz": bins at exactly 500.0 and 4000.0 Hz exist (rfftfreq(4320,1/48000) gives exactly 500.0 and 4000.0)
   and are kept (inclusive band). The test vectors confirm the inclusive reading, but the wording could say "keep 500 <= f <= 4000". Floating-point equality at the edge could differ for other fs; I checked 48000, 44100, 16000 (all exact).
8. **Envelope definition (embedder side):** "centred moving RMS over 0.05 s" - window length in samples (2400 vs 2401), edge handling and `1e-6` placement not given. Irrelevant to my decoder (I estimate the envelope from the received signal) but a decoder that tries to invert the envelope would need it. `level_dB` is relative to the envelope (i.e. to host local RMS), which is only implicit.
9. **Layout/canvas:** assumes W, H multiples of 8; no statement of what happens with other sizes, nor how a letterboxed/cropped canvas (V05/V10: 640x272, 480x204 files with canvas 640x272) is referenced. The manifest supplies the canvas, so no problem here. Crop/shift: "lightly cropped" is mentioned in sec. 3 but no convention is given (crop then rescale? pad? alignment of the block grid) - I implemented a pixel-phase x block-offset crop search only; no file needed it.
10. **Viterbi termination:** the spec says 6 zero tail bits but does not explicitly tell the decoder to exploit termination (force end state 0 / forbid 1-inputs in the last 6 steps). I did; a decoder that does not is slightly weaker.
11. **Minor wording:** "Blocks tile the canvas from (0,0); nby = H/8, nbx = W/8" and "flat[rng.permutation(n)] = arange(n) % 108" are clear; "(A further draw rng.random(...) is used only by a QIM variant)" is correctly irrelevant. The default_rng stream-consumption order (permutation then choice) is exactly as the vectors require - no problem.
12. **Test-design note (not a spec issue):** `manifest.json` gives the keys `indep-wrong-V14` and `indep-wrong-A10`, which reveal that these two files are the wrong-key cases. I did not use that information for decisions (my decoders treat every file identically), but those two "no marker" results are therefore not truly blinded.

## 4. Results per file (validity rule only: CRC ok AND version = 1)

| File | Detected | content_id | Note |
|---|---|---|---|
| V01.mp4 | yes | 178278395 | 1280x720, baseline stat |
| V02.mp4 | yes | 222481162 | baseline |
| V03.mp4 | yes | 190059122 | baseline (marginal-ish: z-rms 2.8, final codeword agrees with sign(z) on 98%) |
| V04.mp4 | yes | 68232705 | file 960x540 rescaled to 1280x720 |
| V05.mp4 | yes | 89629401 | native = canvas 640x272 |
| V06.mp4 | yes | 47366214 | file 852x480 rescaled |
| V07.mp4 | yes | 261801603 | 128 kbps; weakest video: baseline agrees only 81% (cos stat: 90-94%), still valid CRC |
| V08.mp4 | yes | 224431863 | baseline |
| V09.mp4 | yes | 17691867 | baseline |
| V10.mp4 | yes | 134364950 | file 480x204 rescaled to 640x272 |
| V11.mp4 | yes | 264782834 | baseline |
| V12.mp4 | yes | 90154310 | baseline |
| V13.mp4 | **no** | null | no valid payload with 4 statistics, 2 scalers, and ~1000 crop hypotheses |
| V14.mp4 | **no** | null | same (manifest key says "wrong") |
| A01.m4a | yes | 59023185 | start 0 s, preamble z=30.7 |
| A02.m4a | yes | 179407982 | z=25.8 |
| A03.mp3 | yes | 135249484 | z=23.6 |
| A04.m4a | yes | 250833561 | z=18.3 |
| A05.wav | yes | 208881557 | z=11.7 |
| A06.m4a | yes | 194541113 | z=30.9 |
| A07.m4a | yes | 103805345 | z=17.3 |
| A08.m4a | yes | 248046501 | z=20.5 (only 4.4 sigma without whitening) |
| A09.m4a | **no** | null | no preamble peak, no non-coherent data-slot peak within -4 s..+4 s |
| A10.m4a | **no** | null | same (manifest key says "wrong") |

20 detections, 4 "no marker". All 20 detected ids are different, 28-bit, and decoded with valid CRC+version.

Extra evidence (for my own confidence only, not used for the decision): for V13 and V14 the statistic computed with the true key is
indistinguishable from the same statistic with 12 random wrong keys (V13 baseline z-rms 1.65 vs null 1.66+-0.10; time-averaged cos 0.98 vs 1.01+-0.07;
V14 6.22 vs 6.35+-0.39), whereas for the marked files it is far above null (V07 1.51 vs 1.00, V03 2.47 vs 1.04). For A09 the non-coherent sync metric is
12.3 at its best lag vs median 6.4 (A10: 10.3; a marked file, A05: 233.7).

## 5. Things I tried that did not help / mistakes

- SNR weighting of blocks by g_est/(local energy) (`wsnr`): equal or worse than the baseline (hurt V03, V07). Dropped.
- Time-averaged statistics: helps for moving content (V07/V03 agreement) but not needed; kept as extra variants.
- A first crop/shift search I wrote was buggy (double-shifted the pixel phase so it only tested block offsets); I rewrote and validated it on a synthetically cropped V07 before trusting its negative result on V13/V14.
- Audio without whitening: only 5 of 8 marked files had the true lag as a >6 sigma preamble peak under plain band-pass (A02/A05/A07 missed), and A08 was only 4.4 sigma with local-RMS normalisation alone; whitening fixed this.
- Not tried: re-embedding-based residual removal, motion compensation, rescale-factor search (zoomed crops), polarity-inverted audio, time-stretch/drift in audio.

## 6. Honest confidence

- 20 detections: very high (>99.9%). Each is a CRC-16 + version=1 pass (about 1e-6 chance per attempt for noise; at most ~50-1000 attempts per file), ids are distinct and plausible, and the Viterbi codewords agree with the hard decisions on 81-100% (mostly 100%) of symbols.
- 4 "no marker": the video decoders and audio decoders are most sensitive to unaligned/zoomed/time-stretched or very-low-level markers. For V14 and A10 the manifest key name itself says "wrong key"; for V13 and A09 I
  can only say that, with the given key, grid-aligned (plus <=31 px crop) video and zero-to +-4 s offset audio show nothing distinguishable from random keys. I cannot exclude a marker that is weaker than my detection limit
  (audio: about -40 dB with 64 kbps codecs on my synthetic host; video: below roughly what V07 shows) or one with geometry changes I did not search (zoom crops, flips, rotation).
- Total effort: roughly 1.5 h of work; decoders are simple numpy code (video ~8 s/file, audio ~1-3 s/file for marked files, up to ~25 s for unmarked files because of the fallback syncs).

## 7. Files

- `/tmp/indep/decoders/video_decoder.py`, `/tmp/indep/decoders/audio_decoder.py`, `/tmp/indep/decoders/chip_common.py` (shared blocks)
- `/tmp/indep/decoders/verify_vectors.py` (spec vector checks), `/tmp/indep/decoders/run_all.py` (batch run), `/tmp/indep/decoders/synth_audio_test.py` (self-made offset test)
- exploratory scripts in the same directory (`explore_*.py`, `stat_variants.py`, `null_test.py`, `crop_search.py`, `shift_search.py` [buggy, see 5], `cache_video.py`); scratch caches in `/tmp/indep/work/`
- `/tmp/indep/results.json`, `/tmp/indep/IMPLEMENTER_REPORT.md`
