# EXP-034 — audio marker: whitened matched-filter detector, level sweep, codecs / platform-like chains

Local lab H0–H2 only, own detectors, generic ffmpeg encoders. **H3–H5 NOT TESTED. Audibility was NOT tested on humans**; the "audibility" columns are an unvalidated masking-threshold proxy (`perceptual.audio_audibility`). Pre-registered in `config.json` before the run (two amendments before the run, both in the config: `trim0p7` → `delay0p7`; nothing amended after). One run, 595 decodes (7 sources × 5 levels × 17 transforms) + 63 controls; full tables in `results-table.md`, raw rows in `results.jsonl`.

## What changed
Embedding is **identical to v1** (verified `allclose`; flat 500–4000 Hz DSSS, 0.09 s symbols, rate-1/2 FEC, local-RMS envelope). Only the **detector** changed: an STFT cross-correlation weighted by 1/(smoothed received power) — a matched filter for a coloured host — instead of the v1 time-domain correlator. Sync is by preamble cross-correlation (globally whitened), the best of 6 peaks chosen by the STFT preamble statistic. The ablation `plain` uses the same STFT grid with uniform weights.

## Results (exact id recovery; pooled over the 5 codec transforms aac128/aac64/aac32/mp3_64/opus24 × 7 sources = 35 cells per level)
| level (dB re local RMS) | v1 (unchanged) | plain STFT | **whitened** | closed-set (whitened) |
|---|---|---|---|---|
| −26 (old working point) | 25/35 (71 %) | 25/35 | **35/35 (100 %)** | 35/35 |
| −32 | 5/35 (14 %) | 13/35 (37 %) | **32/35 (91 %)** | 32/35 |
| −38 | 0/35 | 0/35 | 20/35 (57 %) | 21/35 |
| −44 | 0/35 | 0/35 | 13/35 (37 %) | 13/35 |
| −50 | 0/35 | 0/35 | 5/35 (14 %) | 5/35 |

Paired exact McNemar white vs v1 on identical files: −26 dB 10 vs 0 (p = 0.002); −32 dB 27 vs 0 (p = 1.5e−8); −38 dB 20 vs 0 (p = 1.9e−6); never a file that v1 decodes and white does not. White vs plain at −32/−38: 39 vs 0 (p = 3.6e−12) → the gain comes from the **whitening**, not from the STFT grid.

## Pre-registered hypotheses
- **H_A1 supported** (−32 dB: white 32/35 ≥ 90 %, v1 5/35 ≤ 50 %).
- **H_A2 supported**: v1 never reaches 90 % at any tested level (its best is 71 % at −26 dB, with 2 content failures even with no codec); white reaches it at −32 dB.
- **H_A3 supported**: 0 false detections in 63 control decodes (unmarked with the true key, marked with a wrong key) for all four decoders; 0 closed-set null acceptances of 280 (Wilson 95 % upper bound 1.35 %).
- **H_A4 NOT supported**: closed-set does not lower the 90 % level (both −32 dB). The whitened null statistic is already ≈ N(0, 1) (σ_null 0.77–1.04 over all decodes), so the blind FEC decoder is already close to what a codebook can do at this operating point.
- **H_A5 supported** (at −32 dB, 7/7 for loudnorm+AAC64, gain+compressor+AAC64, noise-20 dB+AAC64, echo+AAC64, bed+AAC64; 6/7 for the telephone chain HP300/LP3400+AAC32).
- **H_A6 (descriptive limits)**: `speed1p03` (atempo 1.03) recovers **0/35 at every level** — a 3 % time-scale change breaks the fixed symbol grid (drift 0.3 s over the layout). `room_mic` (low-pass + echo + noise 15 dB + AAC64 — a synthetic proxy, not a real loudspeaker-to-microphone path): 7/7 at −26, 6/7 at −32, 3/7 at −38, 0 below.
- **H_A7 supported** (see above).

## Findings beyond the pre-registered hypotheses (labelled as such)
- **Diagnosis of the old 1/6 audio failure (EXP-026):** the v1 correlator fails on speech hosts even at −26 dB with no codec (speech_a mean |z| 1.19, speech_b 0.85 vs 3.2–4.2 for the others); the whitened detector reaches |z| 5.9–6.5 on the same files at −32 dB. The cause is the host's bursty, strongly tonal energy inflating the correlator noise, which whitening removes.
- **Hardest host class is noise-like audio:** the stationary pink-noise host decodes 5/5 at −26 dB but only 2/5 at −32 dB and 0 below (|z| 1.54 at −32 dB even with no codec — nothing to whiten, so codec noise dominates). The tonal synthetic host decodes 5/5 at every level down to −50 dB; per-source spread at −38 dB ranges from 0/5 (speech_a) to 5/5 (flite, tonal). A fixed level cannot be right for all hosts → per-host level selection (autotune) is needed (EXP-036).
- **Sync** (cells where white decodes): median |lag error| 0 samples, p95 13, max 1907 (AAC encoder delay).

## Audibility proxies (NOT human results)
Mean over sources (min–max): −26 dB: 42 % [0–57] of time-frequency cells above the masking threshold, NMR p95 26 dB, A-weighted SNR 21.7 dB; −32 dB: 34 % [0–52], NMR p95 20 dB, SNR 27.7 dB; −38 dB: 25 %, 14 dB, 33.7 dB. By these proxies even −32 dB is still partly above the mask in many cells; whether that is audible is exactly what only the ABX test (`experiments/human_test/`) can establish. Masking-shaped embedding (`beta > 0`) was explored (not registered): at equal decodability it did not lower the proxies (exploration in the session log; flat embedding was best on the user and speech hosts), so it is not adopted.

## Decision
Adopt the **whitened detector as the audio default** (`audio_v2.symbol_stats(whiten=True)`); working point **−32 dB** with per-host selection; keep embedding unchanged (v1 files remain decodable by the new detector, and the new detector decodes v1-embedded files, as in this experiment).

## Limits
7 excerpts from 5 contents (two contents appear twice at different offsets); generic ffmpeg codecs, not Instagram's; one run; mono; time-scale/pitch changes and real acoustic paths are NOT solved; no human listening data; the audibility proxy is unvalidated; level is relative to the local RMS envelope, so quiet passages carry proportionally quieter marker (and fewer usable correlation energy).
