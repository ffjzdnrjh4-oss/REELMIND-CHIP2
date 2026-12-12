# EXP-044 — audio v2 sync with an unrestricted start-lag search (trimmed multi-copy layouts, no-harm check)

**Evidence scope: local lab H0–H2.** Own detector, generic ffmpeg codecs (AAC 64/32 k, MP3 64 k, Opus 24 k), not Instagram's pipeline; **H3–H5 NOT TESTED**; audibility judged only by proxies, no listening test. Pre-registered in `config.json` (committed before the run). Raw rows `results.jsonl`; analysis `python3 analyze.py` → `results-table.md`, `summary.json`.

## Why
EXP-041b's independent clean-room decoder recovered two files (A13, A23: two copies, the first 2.5 s of copy 1 cut off) that the reference v2 detector missed, because `symbol_stats` searched start lags only within ±2 s of the expected start. A probe showed `max_lag_s = 12` decodes both. This experiment measures the change properly: **narrow** (max_lag_s = 2) vs **wide** (max_lag_s = 12) on the same files.

## Design
- Part 1 (no harm): 7 hosts × 3 levels (−38/−44/−50 dB) × 4 codecs = 84 cells per variant; layout starts at 0.7 s (untrimmed).
- Part 2 (trimmed): 4 long hosts (`user_long`, `speech_long`, and two concatenations of 14-s hosts) × 3 levels (−32/−38/−44) × 5 trims (0, 1, 2.5, 5, 8 s cut off before the codec) × 2 codecs = 120 cells per variant; two copies written from 0.5 s.
- Part 3 (controls): wrong-key and unmarked decodes at the 4 codecs (56 control decodes per variant) plus selection-matched null scale (true-key rms vs six decoy keys, each with its own sync search).

## Results (exact id recovery)
| | narrow (±2 s) | wide (±12 s) |
|---|---|---|
| part 1, untrimmed (84 cells) | 68/84 | 68/84 |
| part 2, trim 0 s (24 cells) | 24/24 | 24/24 |
| part 2, trim 1, 2.5, 5, 8 s (96 cells; 24 per trim) | **0/96** | **96/96** |

- Narrow fails from the first trim (1 s) on — as soon as the start of copy 1 is lost; wide recovers every trimmed cell at all three levels and both codecs.
- Part 1 loses exactly the same 16 cells in both variants: the `pink` noise host at −38/−44/−50 dB (12 cells, a noise-like host that needs louder levels, see EXP-040) and `speech_a`/`speech_b` at −50 dB (4 cells). Wide-only cells 0, narrow-only cells 0.

## Pre-registered hypotheses
- **H_W1 supported.** Trim ≥ 2.5 s at −32/−38 dB (48 cells): wide 48/48 (≥ 80 % required), narrow 0/48 (≤ 25 % required).
- **H_W2 supported.** Wide 68 vs narrow 68 of 84 (no harm).
- **H_W3 supported.** 0 false detections among the 56 wide control decodes (wrong key and unmarked; 0 for narrow too); wrong-id valid decodes 0; true-key/decoy z-rms on unmarked files 0.98 (wide) and 0.97 (narrow), inside 0.9–1.1.
- **H_W4 supported.** Median decode time 7.3 s (wide) vs 7.4 s (narrow), ratio 0.98 (shared-CPU run; indicative).
- **H_W5 (descriptive).** Narrow fails at every trim ≥ 1 s; wide did not fail at any tested trim (up to 8 s of two copies; copy 2 then starts 2.9 s into the file).

## Decision (pre-registered rule: adopt if H_W1, H_W2 and H_W3 hold)
`audio_v2.symbol_stats` default `max_lag_s` is now `MAX_LAG_S = 12.0` (search every start at which a full layout fits, ≤ 12 s from the expected start). Regression test `test_trimmed_first_copy_is_found_by_the_default_wide_lag_search`. **EXP-034…043 were produced with the narrow default (2.0 s)**; their numbers are unchanged by this decision (they used untrimmed layouts, where the two variants were identical in part 1).

## Limits
- Part 2 is saturated (wide 96/96), so it cannot show where the wide search fails; weaker levels (−50 dB), trims beyond the second copy's start, and a marker starting later than 12 s into a long file were not tested. A 12-s window does not cover a layout that begins later than that (e.g. an embed `start` ≥ 12 s without `expected_start`).
- Four long hosts (two real recordings and two concatenations); codecs generic; no time-scale change (still the open limit, `experiments/explorations/audio_tempo`).
- Wider search raises the number of candidate lags, hence the null scale in principle; measured null-scale ratio 0.98 on 56 unmarked decodes, but only two codecs per host were scored there.
