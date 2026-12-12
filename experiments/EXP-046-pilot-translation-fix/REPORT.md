# EXP-046 — pilot geometry sync: refine many translation-score maxima instead of the 3 best raw ones (paired old vs new estimator)

**Evidence scope:** local lab (H0–H2): our own detector and generic ffmpeg transforms on CC-BY sample footage; visibility only through unvalidated proxies (no human test). **H3–H5 NOT TESTED.** Pre-registered in `config.json` (committed before the first decode of this experiment; the code change itself, `geometry.N_LOCAL_MAXIMA` 3 → 24, was made earlier after a one-file diagnostic, see `config.json` and `../explorations/scale_boundary/NOTE.md`). Data: `results.jsonl` (1240 rows, 0 harness errors), `results-table.md`, `summary.json`; runner `run.py`, analysis `analyze.py`.

## Question
After the diagnostic on one 1080p file (the true translation had refined coherence 1.000 but was never refined because 3 spurious raw lattice maxima outranked it), does refining 24 raw maxima per sign and ranking them by *refined* coherence raise closed-set pilot recovery on the 16 EXP-042 clips, without harming any cell, without false acceptances and without slower decoding?

## Design
The 16 clips of EXP-042 (14 landscape from 7 sources, 2 vertical derivatives), 3 s each; marker α 8 / n_pos 10 / FEC, CRF-18 export, K = 12 pilots at amplitude 0.6, 1.0 or 1.5 (+ a no-pilot base arm used only for the visibility/size reference). Eleven transforms (hflip, rot180, rot90, rot +2°, rot −5°, scale 0.8 + pad, zoom 1.25, crop 9:16 where the width allows, screen-record chain, rot 3° + 0.9× + CRF 30, mirror + 0.75× + CRF 33). **Every transformed file is decoded by both estimators (paired)**, `N_LOCAL_MAXIMA` 3 (old) vs 24 (new), 60 sync frames, closed-set N = 1000 with 6 per-file decoy keys. Controls: the unmarked export of every clip through none / rot +2° / hflip / screen-record, true key, 8 extra decoy keys, new estimator.

**Disclosure — the clips are not held out with respect to the fix.** The diagnostic file (`classroom` @ 4 s) belongs to these 16 clips, so the claim is "does not harm, and recovers more, on these clips", not a held-out generalisation. The same-estimator rerun differs by chance: the old estimator gave 122/132 core cells here and 124/132 in EXP-043 (same clips and arm, different keys and payload ids), a ±2-cell run-to-run spread.

## Results
Paired closed-set hit, all 11 transforms:

| arm | n | old | new | new-only | old-only | exact McNemar p |
|---|---|---|---|---|---|---|
| K12_a0.6 | 164 | 141 | 143 | 2 | 0 | 0.5 |
| K12_a1.0 | 164 | 154 | 157 | 3 | 0 | 0.25 |
| K12_a1.5 | 164 | 158 | 161 | 3 | 0 | 0.25 |
| **pooled** | 492 | 453 | **461** | **8** | **0** | **0.0078** |

Core set (9 transforms; crop 9:16 only where the width ≥ 1000), new estimator, with the cost proxies relative to the base arm:

| arm | core closed-set (new) | old | Watson D | size |
|---|---|---|---|---|
| K12_a0.6 | **123/132 (93 %, CI 88–96 %)** | 122/132 | +23 % | +5 % |
| K12_a1.0 | 130/132 (98 %, CI 95–100 %) | 129/132 | +59 % | +13 % |
| K12_a1.5 | 130/132 (98 %, CI 95–100 %) | 129/132 | +111 % | +21 % |

Per transform at K12_a0.6 (new): hflip, rot180, rot90, rot ±, zoom 1.25: 16/16; scale 0.8 + pad **11/16**; screen-record 14/16; crop 9:16 2/4; rot 3° + 0.9× + CRF 30 12/16; **mirror + 0.75× + CRF 33 8/16**. At K12_a1.0: scale 0.8 16/16, rot 3° 16/16, mirror + 0.75× 11/16. The new estimator lost no cell that the old one recovered.

## Hypotheses (pre-registered)
- **H_R1 supported** (no harm): pooled new 461 vs old 453; every arm gained.
- **H_R2 supported** (gain ≥ 4 discordant cells): new-only 8, old-only 0, exact McNemar p = 0.0078 (pooled; the three arms share the same clips and transforms, so the pooled p is optimistic because the cells are not independent).
- **H_R3 supported**: K12_a0.6 core 123/132 = 93 % (≥ 90 %).
- **H_R4 NOT supported**: on the 1080p source `classroom` under the screen-record chain K12_a1.5 recovers 1/2 with the new estimator (0/2 with the old). `classroom` @ 20 now decodes in every arm (z ≈ 68–79 vs ≈ 11 before) but **`classroom` @ 4 fails in every arm with both estimators** (sync found, wrong geometry, z ≈ 10–12).
- **H_R5 supported**: 192 unmarked decodes, 0 accepted; extra-decoy null accepts 0/240 (Wilson upper 0.88 %).
- **H_R6 supported**: median decode time old 10.9 s, new 11.1 s (ratio 1.02; wall time under shared CPU load, indicative only).

## Decision (pre-registered rule)
H_R1 and H_R5 hold, so the new estimator (`N_LOCAL_MAXIMA = 24`) stays the default. The lowest-amplitude arm with core ≥ 90 % in this experiment is **K12_a0.6** (it stays the recommended pilot for 3-s clips); K12_a1.0 is the documented robust option (+59 % D, +13 % size proxy).

## What was left unexplained, and what followed
The `classroom` @ 4 screen-record failure was investigated afterwards (exploration `../explorations/classroom4_screen_record/`, not pre-registered). Its root cause is **not signal strength**: all 12 pilots are present in the mean frame (DTFT amplitude 4–13× the null rms) and the true translation has refined coherence **0.947**, higher than any spurious candidate (0.938). The defect is the same family as the one EXP-046 fixed: on a 1080p frame the translation window is ±1090 × ±1269 px, the raw integer-grid score map has ≈ 316 000 local maxima, and the true peak (sampled 0.3 px off-grid) has raw coherence 0.81, **rank 49** among them — below the 24 that are refined. Refining the best 128 raw maxima decodes the file (exact payload, closed-set accepted, z 73 vs 11). This is tested properly, with a paired design and controls, in **EXP-049**.

## Limits
Same 16 clips as EXP-042/043 (see the disclosure above); 3-s clips; generic ffmpeg edits, not any platform's pipeline; the cost figures are proxies without human validation; mirror + 0.75× + CRF 33 and crop 9:16 remain the weakest cells.
