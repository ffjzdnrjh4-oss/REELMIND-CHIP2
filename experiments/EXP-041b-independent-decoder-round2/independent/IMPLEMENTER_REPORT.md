# Implementer report: clean-room decoders (EXP-041 re-run, independent implementer 2)

Inputs used: `/tmp/indep2/CLEAN_ROOM_SPEC.md` (revision 2), `/tmp/indep2/testset/` (50 media files + `manifest.json`). Tools: Python 3 + numpy 2.5.3, ffmpeg/ffprobe 6.1.1.
Result: **30 of 50 files detected (video 16/26, audio 14/24)**; every detected file has a CRC-16-valid payload with version = 1. The other 20 are reported "not detected". All 30 recovered content ids are distinct.

## (a) What was implemented

Code lives in `/tmp/indep2/decoders/` (numpy + ffmpeg only; scripts insert that directory into `sys.path`).

| file | role |
|---|---|
| `common.py` | CRC-16/CCITT-FALSE, payload build/check, K=7 (133,171) encoder, soft-decision Viterbi (forced zero final state, input 1 forbidden in the last 6 steps), key-derived layout (`bit_idx`, `signs`), orthonormal DCT matrix, audio burst generator |
| `test_vectors.py` | all spec vectors (see b) |
| `video_decoder.py` | baseline detector of spec §3: ffmpeg decode, rescale to the canvas with swscale bicubic, take raw Y (first W·H bytes of each yuv420p frame, no range conversion), 8x8 block DCT at the 10 positions (u=row, v=column), `s = sum_j sign_j X_j`, `S_k, Q_k` accumulated over blocks with bit_idx=k and over all frames, `z_k = S_k/sqrt(Q_k)`, Viterbi, CRC+version |
| `video_decoder2.py` | same pass, plus weighted variants (block weights from received data: g_est = clip(std/6, .05, 2), noise energy from 19 unmarked low/mid DCT coefficients): 8 statistic variants (norm/raw x {none, g, g/E, 1/E}) |
| `video_shift_search.py` | 8x8 pixel-phase and one-block-offset search on frame-averaged luma (256 lattice hypotheses) |
| `run_video.py` | runs all video hypotheses for all 26 files -> `work/video_results_full.json` |
| `audio_io.py`, `audio_decoder.py`, `audio_final.py` | audio decoder (below) -> `work/audio_results_full.json` |
| `decoy_video.py`, `decoy_audio.py` | wrong-key (decoy) false-accept / null-calibration checks |
| `synth_audio_test.py` | end-to-end synthetic audio embed (spec formula) -> AAC/MP3 -> my decoder |
| `make_results.py` | builds `/tmp/indep2/results.json` from the two result JSONs |

Audio decoder (`audio_decoder.py`, `audio_final.py`):
1. ffmpeg -> mono, 48 kHz, float.
2. Divide by the local RMS (50 ms, same floor 0.1*global RMS + 1e-6) so the marker has roughly constant relative level.
3. Local STFT whitening (2048-pt Hann, hop 512; each bin divided by the square root of its |X|^2 smoothed over 3 frames x 3 bins; effectively per-bin magnitude normalisation). This is what made the noise Gaussian-like (|c| 50/99.9 percentile 0.68/3.5, as for N(0,1)); a global 1/P whitening gave heavy tails and false peaks of hundreds of sigma at file edges.
4. FFT cross-correlation of the whitened signal with all 116 burst templates `burst_k` -> `c_k(p)`; one global robust sigma (MAD) per file; values clipped at |c|<=6 in the energy statistic.
5. Lag scan over every layout start `tau` in (-P, N) (P = 116 L = 501 120): non-coherent clipped energy excess summed over all valid (copy m = 0..3, slot k = 0..115) windows -> z-scored peak statistic `Ez` (relative to the median/MAD of the scan). Needs no preamble, handles lost leading slots (windows outside the file are simply dropped), handles repeats. (Plain preamble correlation was not used for detection.)
6. Candidate lags: top 3 "families" (peaks plus/minus multiples of P are one family), refined to sample level (+-12), then 3 more from a grid prior (stage 2, see (e)).
7. Per candidate: score each copy (j = -1..3 relative to tau) by its own clipped energy excess; hypotheses = {copies with score >= 3, best single copy, all copies with >= 10 valid slots} (duplicates removed); z_k = sum of c over the chosen copies / sqrt(#copies) for the 108 data slots (z = 0 for missing slots); Viterbi; CRC-16 + version = 1.
8. A file is "detected" iff at least one hypothesis is CRC/version valid and all valid hypotheses give the same id.

Decision rule (both media): CRC-16 valid and version = 1, nothing else; no z threshold anywhere.

## (b) Spec test vectors

All run in `test_vectors.py` (output in `work/test_vectors_out.txt`); **all matched the text, no spec defect found**:

| vector | result |
|---|---|
| payload bits for content_id 123456 (`000100000000000111100010...011`) | match |
| CRC = 0x9643 | match |
| convolutional code: 108 coded bits for that payload | match (exact string) |
| layout 16x16, key `spec-test-key`: `bit_idx [[2,3],[1,0]]` | match |
| layout 16x16 `signs` (2x2x10 array) | match |
| layout 128x64: sha256(bit_idx int16 LE) | match |
| layout 128x64: sha256(signs int8) | match |
| layout 128x64: `bit_idx[0,:8] = [83,87,11,99,6,31,105,70]` | match |
| DCT cross-checks: C·Cᵀ = I; X[0,0] of constant-100 block = 800 | match |
| audio `burst_0[:6]`, `burst_9[:6]` (L = 4320, fs = 48000) | match, max abs error 3.5e-10 / 3.6e-10; unit RMS confirmed |
| (own, not a spec vector) Viterbi round trip, noiseless and sigma 0.9 | OK |
| (own) synthetic end-to-end audio: embed per spec §4 formula, AAC 64k / MP3 64k, decode | OK at -26/-32/-38 dB both codecs, -44 dB MP3 only; wrong key -> not detected |

The spec has no end-to-end vector for video or audio; the real files and my synthetic embed are the only end-to-end evidence.

## (c) Ambiguities, omissions, errors found in the spec (numbered)

No numeric error. Items are omissions or guesses; "mattered?" says whether the choice changed any result.

1. **Canvas dimension order.** "128x64 canvas" is not stated to be W x H. I took W=128, H=64 -> nby=8, nbx=16; the layout hashes match with that reading. (I did not test the 16x8 alternative.) Mattered: no.
2. **DCT axes.** Rev. 2 fixes u=row, v=column. I used exactly that and never tried a transposed alternative; 16 videos decode, so it is right. Mattered: no.
3. **"Any reasonable resampler" for rescaled files.** I used ffmpeg swscale bicubic stretched to the manifest canvas (no aspect-ratio preservation). Native sizes differ from canvas for V04 (426x180 -> 640x272, the aspect ratios differ by 0.6%), V05, V07, V08, V12, V20, V21. Six of the seven decoded with bicubic. For V05 (not detected) I tried 7 other swscale flags (bilinear, lanczos, spline, area, neighbor, bicublin, bicubic+accurate_rnd) with no change. Mattered: probably not.
4. **Frame handling.** The spec does not say whether all decoded frames count equally, or what to do with duplicated/dropped frames after frame-rate conversion. I weight all decoded frames equally. Unknown effect.
5. **Geometry (crop/shift).** Not normative. I assumed no geometric change beyond rescale. As a check I searched 256 lattice hypotheses (pixel phase 0..7 and block offset 0/1 per axis) on frame-averaged luma: no new detections. Strongly marked files also decode at many wrong lattices (the CRC/code absorbs small misalignment), so "decodes at shift != 0" is not by itself evidence of a shift. Mattered: no.
6. **Luma range / chroma.** I never converted range (raw Y codes, as rev. 2 says). Worked. All files reported `yuv420p`, range unspecified.
7. **Block gain g.** Not recoverable; baseline does not need it. My weighted variants (g estimated from the received block) were no better than the baseline on any file and flipped none (video_decoder2).
8. **z calibration.** Confirmed the rev. 2 warning: the static video V10 (180 near-identical frames) has null z rms ~12-14 (about sqrt(180)); decoy-key z rms is 0.3 for V19 and 12-14 for V10/V11. I never thresholded z.
9. **Viterbi termination.** Forced end state 0 and tail inputs 0. I did not test the unterminated variant.
10. **Audio layout start range.** §4 says the start is "approximately 0 s, unknown up to +-2 s"; §5 says "0 ... a few seconds". Observed starts are 0 to 2.0 s, and two files (A13, A23) have their first 2.5 s cut off (tau = -120000: the first copy loses its first 28 slots, including the whole preamble, and only the second copy is complete). I scanned all tau, so "+-2 s" did not matter, but the statement in §4 is inconsistent with the cut files.
11. **Number of repeats not specified.** §4/§5 say only "may be repeated back to back, only complete repeats are written". In the test set the multi-copy files carry exactly two copies. In A15 (32 s, start 0.6 s) a third complete copy would still fit (ends at sample 1 532 160 < 1 536 000), but its energy score is null (0.8), so the rule is not "as many as fit" (or the embedder caps at 2). I therefore decide copy inclusion per file from the data (per-copy energy), which makes no assumption. Mattered: it made the difference for A21 in an earlier run (including an unmarked partial second copy broke the decode, with the first whitening setting), so some data-driven copy selection is needed.
12. **Codec delay.** Spec says files may be "delayed by codec priming". With this ffmpeg (6.1.1) the peaks land at exact multiples of 2400 samples (50 ms) within about +-2 samples (e.g. 81602, 95999) for AAC, MP3, Opus and WAV alike, so I saw no residual delay; the lag scan would have absorbed one anyway.
13. **Envelope normalisation at the receiver.** The spec gives the embedder envelope exactly; a decoder can only apply it to the received (marked, coded) signal. I did, with the same 50 ms / 0.1 floor. Assumed effect: small.
14. **Audio detection method.** The spec's suggested "find the preamble by cross-correlation" is weak (spec itself says so). I found that a non-coherent energy scan over all 116 slots (preamble needs not be present) is far stronger. Mattered: yes, it is the detection method.
15. **Audio sign convention.** Confirmed by real files: symbol +1 <-> coded bit 1, preamble +1 (preamble z is positive in all 14 decoded files). The spec text is correct and sufficient.
16. **No decision rule for audio sensitivity or minimum level.** Not an error, but the usable range is narrower than "-26 ... -44 dB": my synthetic test shows the decoder fails at -44 dB AAC (per-symbol signal power rho^2 = 0.74, below what the rate-1/2 code needs even with the lag known) and works at -44 dB MP3.
17. **Unspecified hypothesis budget.** The spec quotes ~2^-20 per hypothesis; I report my counts in (e).
18. **Audio mono mixdown / sample rate.** Not defined; all files are mono 48 kHz, so nothing to choose (ffmpeg `-ac 1 -ar 48000`).

## (d) Per-file results

Notation. Video: `zrms` = rms of the 108 baseline z values with the manifest key; `decoy` = same with two other files' keys (the per-file null); `rho` = normalised correlation of z with the Viterbi codeword (about 0.6-0.7 for noise, 0.79-1.00 for decoded files); `kurt` = kurtosis of z (Gaussian 3, binary signal near 1); "valid stat-variants" = how many of the 8 statistic variants also gave a valid payload (same id every time); "valid shift hyps" = number of the 256 lattice hypotheses with a valid payload (same id every time). The deciding statistic is the CRC/version check; the rest is supporting evidence only.

| file | canvas (native if different) | frames | detected | content_id | zrms (manifest key) | zrms decoy keys (mean of 2) | rho | kurt(z) | valid stat-variants (of 8) | valid shift hyps (of 256) |
|---|---|---|---|---|---|---|---|---|---|---|
| V01.mp4 | 768x432 | 36 | no | - | 4.85 | 4.92 | 0.66 | 2.36 | 0 | 0 |
| V02.mp4 | 768x432 | 38 | YES | 267427579 | 6.45 | 4.38 | 0.87 | 1.53 | 6 | 2 |
| V03.mp4 | 1280x720 | 90 | YES | 102389445 | 6.95 | 5.04 | 0.79 | 1.71 | 6 | 1 |
| V04.mp4 | 640x272 (native 426x180) | 74 | YES | 92490605 | 26.40 | 3.80 | 1.00 | 1.01 | 8 | 46 |
| V05.mp4 | 1920x1080 (native 1440x810) | 90 | no | - | 7.69 | 8.43 | 0.64 | 2.52 | 0 | 0 |
| V06.mp4 | 1280x720 | 90 | YES | 99951766 | 65.90 | 7.49 | 1.00 | 1.00 | 8 | 50 |
| V07.mp4 | 768x432 (native 384x216) | 38 | YES | 139518142 | 11.27 | 2.79 | 0.99 | 1.09 | 8 | 21 |
| V08.mp4 | 1920x1080 (native 1440x810) | 90 | YES | 70906153 | 39.10 | 8.09 | 0.99 | 1.07 | 8 | 20 |
| V09.mp4 | 768x432 | 72 | YES | 203523305 | 17.49 | 7.04 | 0.98 | 1.17 | 8 | 17 |
| V10.mp4 | 720x400 | 180 | no | - | 13.91 | 12.46 | 0.68 | 2.58 | 0 | 0 |
| V11.mp4 | 720x400 | 180 | YES | 225305127 | 33.16 | 14.38 | 0.97 | 1.21 | 8 | 5 |
| V12.mp4 | 1280x720 (native 960x540) | 75 | YES | 114737227 | 32.41 | 2.64 | 1.00 | 1.01 | 8 | 64 |
| V13.mp4 | 1920x1080 | 90 | YES | 27462051 | 66.44 | 8.39 | 1.00 | 1.01 | 8 | 42 |
| V14.mp4 | 1280x720 | 75 | no | - | 1.96 | 1.96 | 0.66 | 2.98 | 0 | 0 |
| V15.mp4 | 768x432 | 38 | no | - | 4.10 | 3.94 | 0.70 | 1.99 | 0 | 0 |
| V16.mp4 | 960x536 | 180 | YES | 161685274 | 20.28 | 10.26 | 0.96 | 1.28 | 8 | 6 |
| V17.mp4 | 768x432 | 36 | no | - | 4.67 | 4.49 | 0.66 | 2.05 | 0 | 0 |
| V18.mp4 | 960x536 | 180 | no | - | 5.26 | 4.79 | 0.63 | 2.90 | 0 | 0 |
| V19.mp4 | 1024x576 | 90 | no | - | 0.27 | 0.28 | 0.63 | 2.77 | 0 | 0 |
| V20.mp4 | 720x400 (native 540x300) | 180 | YES | 223767454 | 56.30 | 11.88 | 1.00 | 1.04 | 8 | 16 |
| V21.mp4 | 960x536 (native 640x356) | 180 | YES | 210123675 | 35.07 | 8.91 | 0.99 | 1.07 | 8 | 41 |
| V22.mp4 | 768x432 | 36 | YES | 209655868 | 8.22 | 4.78 | 0.94 | 1.36 | 6 | 4 |
| V23.mp4 | 1280x720 | 90 | no | - | 5.24 | 5.11 | 0.61 | 2.60 | 0 | 0 |
| V24.mp4 | 1024x576 | 90 | YES | 47368824 | 6.33 | 0.47 | 1.00 | 1.03 | 8 | 55 |
| V25.mp4 | 1280x720 | 60 | YES | 53282416 | 2.74 | 1.03 | 0.94 | 1.41 | 8 | 5 |
| V26.mp4 | 1280x720 | 90 | no | - | 5.09 | 5.21 | 0.65 | 2.42 | 0 | 0 |

Weakest video detections (least margin): V03 (rho 0.79, 6 of 8 variants, 1 of 256 shifts) and V02 (rho 0.87, 6 of 8). The valid CRC on the single baseline hypothesis is the evidence for them (false-accept chance about 1e-6); the other variants all agree on the id.

Audio. `tau` = recovered layout start (samples / seconds, negative = layout began before the file); `Ez` = z-score of the top lag-scan peak (null peaks reach about 5.4-7.7 sigma, in manifest-key and decoy-key runs alike); "copies" = copy indices (relative to tau) used by the first valid hypothesis; "data z rms" and "preamble z" are on the combined slot values; "valid / tried" = valid hypotheses out of decodes tried (all valid ones agree on the id); "decoy Ez" = top peak when the same file is scanned with another file's key.

| file | detected | content_id | tau (samples / s) | peak Ez | copies | data z rms | preamble z | valid / tried | decoy-key Ez | best grid-stage Ez |
|---|---|---|---|---|---|---|---|---|---|---|
| A01.mp3 | no | - | null-like | 6.2 | - | - | - | 0 / 12 | 5.8 | 4.4 |
| A02.m4a | no | - | null-like | 5.8 | - | - | - | 0 / 12 | 6.0 | 3.6 |
| A03.mp3 | no | - | null-like | 6.1 | - | - | - | 0 / 12 | 6.7 | 3.9 |
| A04.wav | YES | 61592859 | 81602 / 1.700 | 223.9 | [0] | 19.1 | 55.0 | 2 / 12 | 5.3 | 5.2 |
| A05.m4a | YES | 36821649 | 95999 / 2.000 | 247.5 | [0] | 11.9 | 32.6 | 2 / 12 | 7.0 | 3.7 |
| A06.m4a | no | - | null-like | 5.7 | - | - | - | 0 / 12 | 6.8 | 4.5 |
| A07.m4a | YES | 128172253 | 43200 / 0.900 | 203.4 | [0] | 7.1 | 18.2 | 2 / 12 | 6.5 | 4.1 |
| A08.m4a | no | - | null-like | 6.4 | - | - | - | 0 / 12 | 5.9 | 4.6 |
| A09.m4a | no | - | null-like | 7.0 | - | - | - | 0 / 12 | 6.3 | 4.0 |
| A10.m4a | YES | 107188649 | 0 / 0.000 | 213.8 | [0] | 9.1 | 29.6 | 2 / 12 | 6.0 | 4.0 |
| A11.m4a | YES | 103454948 | 24000 / 0.500 | 177.8 | [0] | 7.0 | 17.9 | 2 / 12 | 6.1 | 3.8 |
| A12.m4a | no | - | null-like | 5.4 | - | - | - | 0 / 12 | 6.8 | 3.8 |
| A13.mp3 | YES | 152114946 | -120000 / -2.500 | 230.9 | [0, 1] | 8.7 | 13.2 | 3 / 13 | 6.1 | 4.5 |
| A14.m4a | YES | 58526788 | 0 / 0.000 | 178.8 | [0] | 7.4 | 17.7 | 2 / 12 | 5.9 | 3.9 |
| A15.m4a | YES | 96585741 | 28800 / 0.600 | 279.8 | [0, 1] | 13.4 | 41.0 | 3 / 13 | 7.7 | 3.7 |
| A16.m4a | YES | 179166333 | 62400 / 1.300 | 187.0 | [0] | 6.1 | 19.3 | 2 / 12 | 6.4 | 4.3 |
| A17.m4a | no | - | null-like | 5.7 | - | - | - | 0 / 12 | 6.9 | 3.9 |
| A18.m4a | no | - | null-like | 6.8 | - | - | - | 0 / 12 | 6.4 | 5.4 |
| A19.mp3 | YES | 41044247 | 19200 / 0.400 | 219.9 | [0] | 13.1 | 24.0 | 2 / 12 | 5.9 | 3.6 |
| A20.opus | YES | 6978026 | 0 / 0.000 | 193.7 | [0] | 9.8 | 30.0 | 2 / 12 | 7.0 | 3.9 |
| A21.m4a | YES | 16766796 | 0 / 0.000 | 28.3 | [0] | 2.3 | 3.4 | 2 / 12 | 7.3 | 3.8 |
| A22.m4a | YES | 221893824 | 52800 / 1.100 | 114.5 | [0, 1] | 5.2 | 16.1 | 3 / 13 | 5.9 | 4.1 |
| A23.m4a | YES | 186998229 | -120000 / -2.500 | 261.7 | [0, 1] | 13.3 | 31.2 | 3 / 13 | 5.6 | 3.9 |
| A24.m4a | no | - | null-like | 5.9 | - | - | - | 0 / 12 | 5.8 | 4.0 |

Notes on the audio table. In A13/A23 the first copy starts 2.5 s before the file (28 leading slots, including the 8-symbol preamble, are lost); both decode only because the second copy is complete. In A15 and A22 the two copies are at tau and tau+P (A15: 28800 and 529920). Weakest audio detection: A21 (peak 28 sigma, data z rms 2.3); it validates at the first candidate lag with two agreeing hypotheses. Some files have near-identical host loudness/spectrum statistics (A02/A16, A22/A24, A10/A17), which suggests a shared host with different marking; I did not use that as evidence for any decision.

## (e) Hypotheses and variants tried (counts)

Video, per file:
- Baseline hypothesis (spec §3 detector, bicubic rescale, all frames): 1. This alone validated every one of the 16 detected files (false accept about 1e-6 each).
- 7 further statistic variants on the same pass (raw/normalised x block weights g, g/E, 1/E): 8 total including baseline. No file other than the 16 validated; the valid variants always carried the same id.
- 256 lattice-shift hypotheses (8 pixel phases x 2 block offsets per axis) on frame-averaged luma. No new file validated.
- V05 only: 7 other resampler flags (baseline statistic). Nothing.
- So at most 264 hypotheses/file (271 for V05) -> worst-case false-accept about 2.7e-4 per file; but the 16 positives are individually supported by the single baseline hypothesis, and the 10 negatives had zero valid hypotheses.

Audio, per file:
- Final run: 3 open-scan lag families + 3 grid-stage lag families, each with up to 3 copy-set hypotheses (selected copies / best copy / all copies; duplicates removed): 12-14 Viterbi decodes per file -> false-accept <= 1.4e-5 per file.
- Stage 2 (grid prior): I noticed after the first run that every strong peak lay on a multiple of 2400 samples (50 ms) to within 2 samples; I added the 3 best grid-aligned lags (+-4 samples) not already in the open families as extra candidates. This is a prior learned from this test set. It produced **no detection** that the open stage had not already found (every detection comes from stage 1); I report it for transparency.
- Development-time looks at the same files before the final settings (counted for honesty): a first version with global whitening (4 files, 5 copy-sets), a second version with wider local whitening (tw=12, fw=3) on all 24 files (1 refined peak x 5 copy-sets); parameter sweeps (whitening smoothing, STFT size, local normalisation on/off) were run only on known-positive files at their known lag and used only to choose tw=1, fw=1. Same detected set (14) in the exploratory and final runs, with the same ids. Total decodes any single file saw across all runs: roughly 20-30.
- Decoy checks: video, each file with two other files' keys (52 baseline hypotheses): 0 valid; audio, each file with another file's key (294 decodes): 0 valid. Synthetic audio: 10 embeds (5 levels x AAC/MP3) decoded with the right key; one wrong-key control: not detected.

## (f) What did not work / limitations

- First audio whitening (global 1/P filter, 1 s local sigma): heavy-tailed c with single-slot outliers (947 sigma at a file edge) and absurd lag-scan peaks (e.g. 78 000 "sigma" in a file that is a null); tried on only 4 files (A01, A02, A04, A05): A04 decoded, A05 did not (wrong peak chosen). Replaced by local STFT whitening, which fixed this.
- Weighted video statistics (matched-filter-style weights from the received block) never beat the plain baseline and flipped no file.
- Shift/offset search (256 hypotheses) and resampler variants: nothing new.
- Plain preamble correlation was not usable for detection; the energy scan over all slots replaced it.
- Sensitivity limit (audio): with a null-file host (A02) and my synthetic embed, detection works at -26/-32/-38 dB for AAC 64k and down to -44 dB for MP3 64k; at -44 dB AAC the lag search gives a null-like peak (Ez 6) and even with the correct lag the per-symbol signal power (rho^2 = 0.74, 76% sign agreement) is too low for the code. At -50 dB nothing. So "not detected" does not prove absence of a very weak audio marker.
- Likewise for video, a marker weaker than the file's host/codec noise cannot be told from a null: the 10 undetected videos have z statistics indistinguishable from their wrong-key decoys (e.g. V14 1.96 vs 1.94/1.98, V19 0.27 vs 0.27/0.29, V15 4.10 vs 4.09/3.78, V10 13.9 vs 13.0/11.9), with Gaussian-like z (kurtosis 2.0-3.0, rho 0.61-0.70). I cannot distinguish "no marker" from "other key" from "marker destroyed", and make no claim about which.
- Time-scale changes (open limit in the spec) were not handled or checked.
- Cross-key search (testing each file against the other files' keys as a candidate "other key") was deliberately not done; the task was the manifest key only.

## (g) Paths opened / not opened

Opened or listed (all inside `/tmp/indep2/`): `CLEAN_ROOM_SPEC.md`, `testset/manifest.json`, the 50 media files (through ffmpeg/ffprobe only, which read the files and write nothing), `ls` of `/tmp/indep2/`, `testset/`, `decoders/`, `work/`; my own code and scratch under `decoders/` and `work/` (scratch: `work/synth/*.wav|m4a|mp3` synthetic test files). Outputs written: `decoders/*`, `work/*`, `results.json`, this report.
Not opened, listed, searched or read: anything outside `/tmp/indep2/` (no `/home`, `/root`, other `/tmp` paths, no dot-directories, no reference implementation, no network). Unavoidable side effects: the python interpreter/numpy and the ffmpeg binary load their own system libraries; `nproc`, `free -m`, `ffmpeg -version`, `python3 -c "import numpy"` were run. No pip packages other than numpy were used. Never used: file names, key strings, file order or metadata as evidence for any decision (the only metadata used is the canvas size from the manifest and `-ar 48000`, both required to run the spec's algorithm; ffprobe stream info was used only to see native resolution/frame rate, not as evidence). Resource limits respected (at most 2 processes at a time, `nice -n 10`, every command under about 10 minutes).

Reproduce: `python3 decoders/test_vectors.py; python3 decoders/run_video.py; python3 decoders/audio_final.py; python3 decoders/make_results.py` (decoys: `decoy_video.py`, `decoy_audio.py`; synthetic: `synth_audio_test.py`).
