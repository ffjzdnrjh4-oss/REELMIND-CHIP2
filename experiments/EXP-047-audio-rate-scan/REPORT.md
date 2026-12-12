# EXP-047 — audio time-scale (rate) tolerant synchronisation

**Evidence scope:** local lab (H0–H2), own detector family, generic ffmpeg codecs; the retiming is `asetrate+aresample` (plain resampling: speed **and** pitch change). Audibility not assessed. Whether any platform retimes audio is unknown (H3). **H3–H5 NOT TESTED.** Pre-registered in `config.json` (commit `73e7277`, before the run). Data: `results.jsonl` (about 540 rows, 0 errors), `results-table.md`, `summary.json`. Reproduce: `W=2 python3 run.py; python3 analyze.py` (needs the audio corpus in `/tmp/aud_corpus`, not in the repo).

## Why
The exploration `explorations/audio_tempo` had shown that the v2 detector decodes **only** unscaled audio: even a 0.01 % resampling error fails 0/3, because one lag is used for the whole 10.44 s layout and coherent correlation over the 0.5–4 kHz burst needs the lag right to about 0.25 ms (time-scale error ≲ 2·10⁻⁵). `reelmind_chip/audio_rate.py` (new) searches (lag, ε) jointly: per-symbol normalised cross-correlation curves of the whitened, decimated signal are computed once (stage 1) and a hypothesis grid (|ε| ≤ 1.5·10⁻³, step 3·10⁻⁵) is scored with contiguous slice-adds; the best three peaks are refined by resampling (cubic) on a 10⁻⁵ grid and by a lag search to the sample (stage 2); decoys run the same search, so the closed-set null stays selection-matched.

## Design
7 hosts × 2 levels (−38, −44 dB) × 7 asetrate values (48 000 Hz = no retime; ε = ±2.1·10⁻⁴, ±7.1·10⁻⁴, ±1.3·10⁻³) × 3 codecs (AAC 64, MP3 64, Opus 24) = 294 cells per variant (`fixed` = `audio_v2.symbol_stats` defaults, `rate` = `audio_rate.symbol_stats_rate`), plus 84 tier-2 cells outside the default range (ε = +6.0·10⁻³, −3.0·10⁻³), 42 unmarked + 42 wrong-key controls and 42 null-scale measurements. Retiming is applied before the codec.

## Results (exact content-id recovery)
| ε of the received audio | fixed (current default) | rate scan |
|---|---|---|
| 0 (no retime) | 36/42 (86 %) | 36/42 (86 %) |
| ±2.1·10⁻⁴ | 0/42, 0/42 | 35/42, 35/42 |
| ±7.1·10⁻⁴ | 0/42, 0/42 | 36/42, 36/42 |
| ±1.3·10⁻³ | 0/42, 0/42 | 35/42 (+), 32/42 (−) |
| +6.0·10⁻³ / −3.0·10⁻³ (outside the range) | 0/42, 0/42 | 0/42, 0/42 |

At every retimed tier-1 rate the fixed detector recovers **0 of 252** cells, the rate scan **209 of 252 (83 %)**, i.e. 0.97 of its own no-retime recovery. All 7 non-recovered cells of the six non-`pink` hosts are `speech_a` on Opus 24 (3), `speech_b` MP3 at −44 dB (1) and `tonal` at −44 dB at the edge of the range, ε = −1.3·10⁻³ (3). **The 36 remaining failures are the `pink` host, which fails at every rate including no retime for both variants** (a noise-like host is a known weak case at these levels; EXP-040's autotune exists for it); the rate scan neither helps nor hurts there.

## Hypotheses (pre-registered)
- **H_V1 supported.** Retimed cells: rate 209/252 (83 %) = 0.97 × its no-retime recovery (≥ 0.90 required); fixed 0/252 (≤ 25 % required).
- **H_V2 supported.** No harm at no-retime: rate 36 vs fixed 36 of 42.
- **H_V3 supported.** Controls: 0 valid detections in 84 control decodes of the rate variant (and of the fixed variant); true-key z-rms / matched-decoy z-rms on unmarked audio **1.00** over 42 measurements (0.9–1.15 required): the selection over about 100 time-scale hypotheses does not inflate the true-key null relative to decoys that run the same search.
- **H_V4 supported.** Median decode time fixed 2.1 s, rate 3.6 s (×1.67; ≤ ×3). Closed-set acceptance with 6 decoys costs about 7 searches (~25 s per file).
- **H_V5 supported.** The estimated ε is within 3·10⁻⁵ of the true value in 209/209 exact recoveries (median error 2.2·10⁻⁶, max 1.2·10⁻⁵).
- **H_V6 (descriptive).** Outside ±1.5·10⁻³ (ε = +0.6 % and −0.3 %) the default range finds nothing (0/84), as expected: the burst itself is time-scaled, so the stage-1 curves lose coherence; an outer coarse loop that resamples first was not built.
- Wrong-id valid decodes: 0.

## Decision (pre-registered rule)
H_V1, H_V2 and H_V3 hold, so the rate scan is exposed as the **opt-in** `reelmind-chip detect --audio --audio-rate-scan` (`cli.detect_audio(..., rate_scan=True)`), used only when the ordinary decode finds nothing. It is **not** the default: it adds decode time and a second CRC test (blind acceptance by either route is two tests; the closed-set path should use decoys that run the same search, as in this experiment). **A6 changes from "open limit" to "partly solved":** plain-resampling time-scale errors up to ±1.5·10⁻³ (e.g. a 0.1 % audio/video duration conform) are now recoverable.

## Still open (not solved, not claimed)
- Errors larger than 0.15 % and real speed edits (±5 %, ×1.25, ×0.5); they need an outer loop that resamples first (≈ 3 s per hypothesis ε-block), not built or tested.
- **Pitch-preserving tempo changes (WSOLA / `atempo`)** distort the bursts themselves; not covered, not tested in this experiment.
- Layouts that start later than 2 s (the rate scan uses a ±2 s lag window; the ordinary route searches ±12 s) and multi-copy layouts: the scan decodes ONE layout copy (no combining gain, no use of a second copy when the first is trimmed). An independent review of the code (not of the result) found this; it is documented in the CLI help.
- 7 hosts, 3 codecs, 2 levels; the `pink` host (noise-like) fails regardless; blind acceptance multiplicity (two decodes) is not measured at the 10⁻⁴ level by 84 controls and rests on CRC-16 + version theory.

## Development disclosure
Before registration the prototype was tried on one host (`speech_a`, −32 dB, no codec) at asetrate ratios 1.0, 0.9993, 1.001, 0.9988, 1.0013, 0.9995, 1.0004. The first version failed at 0.9993 and 0.9988 (time-scale refinement grid too coarse for the coherent peak; lag trio too narrow); both were fixed before the experiment. Those rows are not part of it.

**Bug found after the run (not affecting its numbers).** A CLI test on a 12-s file (layout 10.44 s) showed that `audio_rate.scan` returned no candidate when the file is barely longer than the layout: the lag window was bounded by `len(y) - total * (1 - eps_max)`, which ignores that a stretched layout is longer, so every hypothesis ran past the end of the data. The bound is now `len(y) - total * (1 + eps_max) - 2 L`. All hosts of this experiment are 14 s long and the window there is limited by `expected_start + 2 s` (96 000 samples) under both bounds, so the experiment used identical lag windows; regression test `test_rate_scan_on_a_file_barely_longer_than_the_layout`. Files shorter than layout + about 2.2 s now have a smaller lag window (a 14-s file: still ±2 s).
