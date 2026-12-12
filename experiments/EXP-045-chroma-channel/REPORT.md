# EXP-045 — chroma-plane spread spectrum and luma+chroma diversity vs the luma marker (NEGATIVE result: not adopted)

**Evidence scope: local lab H0–H2.** Own detectors, generic ffmpeg transforms, not Instagram's pipeline; **H3–H5 NOT TESTED**. Visibility is reported only through unvalidated proxies (PSNR, CIELAB ΔE76, a crude smoothed ΔE, Watson D for luma arms); **no human test**. Pre-registered in `config.json` (committed before any chroma marker was embedded; one disclosed amendment below). Raw rows: `results.jsonl`; analysis: `python3 analyze.py` → `results-table.md`, `summary.json`.

## Question
Same payload, FEC, key-derived layout, block-DCT positions and closed-set decoder, but carried in the half-resolution 4:2:0 chroma planes (U and V, independent layouts, equal-weight combining of the two planes) or split over luma and chroma: more recoverability per unit of measured colour difference than luma alone? Motivation: low spatial frequencies in luma pixels, lower chroma QP at high QP, lower human sensitivity to chroma at high spatial frequency. Counter-expectation: desaturation scales the marker, greyscale deletes it.

## Design
6 clips (car_2, pbc_5, faces_5, fruit_5, store_5, bolt_3; 3-s CC-BY sample clips from EXP-042, 432p–576p, local only) × 8 arms × 6 transforms (crf28, crf36, scale 0.75 + crf28, ABR 400k at ×0.5 = the 4 "delivery" cells; sat0.6 + crf28; greyscale + crf28 = channel control) = 288 decodes, 48 visibility rows, 144 control decodes; closed-set N = 1000, per-file null from 8 decoy keys. Chroma gain per 8×8 chroma block = mean of the co-located four luma 8×8 activity gains (floor 0.25).

**Amendment (disclosed, before the main run).** A one-clip smoke run of the runner (arm C16 on `store_5`, to check the code path) showed smoothed ΔE 6.8 at an amplitude whose decoding statistic was far above threshold, so the registered amplitude grid C8…C32 sat far above the useful range. The grid was replaced by C1.5/C3/C6/C12, arm L3 was added, the combined arm became L4.5+C3, and H_C1/H_C3/H_C6 were re-worded to the new names (thresholds unchanged). The smoke rows were discarded; no other result had been seen. (`config.json`, `amendments`.)

## Results (closed-set hit; blind exact in brackets; 6 clips per cell)
| arm | delivery (24 cells) | sat0.6 | greyscale | ΔE smoothed (mean) | ΔE76 mean | size × | PSNR_Y |
|---|---|---|---|---|---|---|---|
| L8 | **24/24** [22] | 6/6 | 6/6 | 0.65 | 1.13 | 1.37 | 39.4 |
| L4.5 | 22/24 [20] | 6/6 | 6/6 | 0.49 | 0.81 | 1.17 | 43.1 |
| L3 | 20/24 [13] | 6/6 | 6/6 | 0.42 | 0.69 | 1.09 | 45.0 |
| C1.5 | 1/24 [0] | 0/6 | 0/6 | 0.39 | 0.61 | 1.00 | 49.0 |
| C3 | 7/24 [4] | 1/6 | 0/6 | 0.65 | 1.09 | 1.03 | 48.6 |
| C6 | 16/24 [12] | 3/6 | 0/6 | 1.30 | 2.44 | 1.18 | 48.1 |
| C12 | 24/24 [23] | 6/6 | 0/6 | 2.66 | 5.32 | 1.48 | 47.5 |
| L4.5+C3 | 22/24 [19] | 6/6 | 6/6 | 0.75 | 1.28 | 1.19 | 43.1 |

At comparable proxy cost the luma marker recovers many more cells: ΔE ≈ 0.4: L3 20/24 vs C1.5 1/24; ΔE 0.65: L8 24/24 vs C3 7/24; a chroma arm reaches 24/24 only at C12, whose smoothed ΔE (2.66) is four times that of L8.

## Pre-registered hypotheses
- **H_C1 FALSIFIED.** Best chroma-only arm among C1.5..C6 (C6): 16/24 = 67 % (Wilson 47–82 %); required ≥ 90 %, falsified < 70 %.
- **H_C2 NOT supported (decision hypothesis).** No chroma-only or combined arm dominates L4.5 (ΔE 0.49, 22/24): C3 0.65/7, C6 1.30/16, C12 2.66/24, L4.5+C3 0.75/22.
- **H_C3 NOT supported.** The smallest-ΔE chroma arm with ≥ 90 % delivery (C12) recovered 6/6 under desaturation to 0.6, against the predicted ≤ 80 %: at that amplitude the 0.6 attenuation is still decodable. Weaker chroma arms do lose under desaturation (C6 3/6, C3 1/6). The weakness is real only for the arms near the decoding threshold.
- **H_C4 supported.** Greyscale: every chroma arm 0/6 (as expected: the channel is deleted); L8 6/6.
- **H_C5 supported.** 144 control decodes (unmarked, true key, crf28 and sat0.6; marked, wrong key): 0 accepted, 0 blind detections (Wilson upper bound 2.6 %).
- **H_C6 formally supported, with no value.** L4.5+C3 22/24 ≥ max(L4.5 22, C3 7), but it equals L4.5 while costing +0.26 ΔE (0.75 vs 0.49): no diversity gain was measured.

## Decision
**Chroma-plane embedding and luma+chroma diversity are not adopted** (decision rule: adopt only if H_C1 and H_C2 hold). They are recorded as rejected architectures with the numbers above.

## Limits
Only 6 clips and 3-s excerpts from low-resolution sample footage (the chroma plane is 216p–288p); one chroma gain rule and one floor, no tuning after seeing results; **the visibility proxies are not valid evidence of human invisibility across colour directions** — chromatic modulation at low spatial frequency may be more or less visible than its ΔE suggests. The comparison therefore says: *by our proxies, luma recovers 3–20× more cells at equal cost*; it does not say chroma is visible or invisible to people. The human kit (`experiments/human_test`) does not contain chroma levels, because the decision rule did not adopt them.
