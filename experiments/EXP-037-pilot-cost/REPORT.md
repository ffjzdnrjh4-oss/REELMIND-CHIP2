# EXP-037 — pilot-constellation cost–robustness frontier

Evidence scope: local lab H0–H2, own detectors, generic ffmpeg edits; visibility only through **unvalidated** proxies (Watson-style D, PSNR_Y, file size), never "imperceptible"; **H3–H5 NOT TESTED**. Pre-registered in `config.json` (committed before the first run). Data: `results.jsonl` (497 decode rows, 48 visibility rows, 24 control rows, 0 decode errors), `results-table.md`, `summary.json`; `analyze.py`. 6 clips (4 sources, 3 s each; cockatoo@5 is the regenerated clean excerpt) × 7 pilot arms + a no-pilot base arm × 12 transforms. The run was restarted once after a session restart; all 48 jobs completed.

## Why
EXP-033 showed pilots (K = 12, amplitude 1.0–1.5) recover rotation / mirror / scale / crop / screen-record in 98 % (closed-set 100 %) of core cells, but at a proxy cost of +73…+140 % Watson D and +24…+39 % file size (H_G4 falsified). Here: fewer, weaker, higher-frequency pilots and more averaged frames.

## Results (cost relative to the no-pilot base arm: Watson D 5.01, size ratio 2.30, PSNR_Y 39.6 dB)
| arm | K | amp | band | Watson D | ΔD | Δsize | PSNR_Y | core closed-set | all-12 closed-set |
|---|---|---|---|---|---|---|---|---|---|
| K12_a1.0_f60 | 12 | 1.0 | 0.075–0.26 | 8.62 | +72 % | +26 % | 36.9 | **53/53 (100 %)** | 69/71 |
| **K12_a0.6** | 12 | 0.6 | 0.075–0.26 | 6.24 | **+25 %** | **+11 %** | 38.4 | **53/53 (100 %)** | 66/71 |
| K8_a0.8 | 8 | 0.8 | 0.075–0.26 | 6.47 | +29 % | +12 % | 38.3 | 37/53 (70 %) | 44/71 |
| K8_a0.8_hi | 8 | 0.8 | 0.15–0.34 | 6.32 | +26 % | +15 % | 38.3 | 27/53 (51 %) | 31/71 |
| K6_a0.9 | 6 | 0.9 | 0.075–0.26 | 6.45 | +29 % | +12 % | 38.3 | 18/53 (34 %) | 23/71 |
| K6_a0.9_hi | 6 | 0.9 | 0.15–0.34 | 6.24 | +25 % | +14 % | 38.3 | 18/53 (34 %) | 23/71 |
| K6_a0.6 | 6 | 0.6 | 0.075–0.26 | 5.66 | +13 % | +6 % | 39.0 | 15/53 (28 %) | 19/71 |

Core set = hflip, rot180, rot90, rot +2°, rot −5°, 0.8× scale + pad, 1.25× zoom, 9:16 crop, synthetic screen-record chain. Per transform, K12_a0.6 recovered 6/6 clips on every core transform (crop916 5/5), 5/6 on rot3+0.9×+crf30, and only 2/6 on mirror+0.75×+crf33 (the hardest combined case; K12_a1.0: 4/6). Controls: 24 unmarked-master decodes through none / rot+2° / hflip / screen-record, **0 closed-set acceptances**, 8 extra-decoy null tests, 0 acceptances.

## Hypotheses
- **H_P1 supported** — K12_a0.6 satisfies core ≥ 90 % with ΔD ≤ +40 % and Δsize ≤ +15 % (the only arm that does).
- **H_P2 supported** — K12_a0.6 core closed-set 100 % (≥ 80 %).
- **H_P3 NOT supported** — the high band is not cheaper by the proxy (0.97 × the low-band D, needed ≤ 0.9) and is not more robust (34 % vs 34 %); the CSF-like Watson table gives no benefit here.
- **H_P4 supported** — 60 averaged frames: 100 % core exact vs EXP-033's 94 % at 30 frames.
- **H_P5 supported** — 0 acceptances in controls.
- **H_P6** (descriptive) as above.

## Findings
1. **Number of pilots matters more than amplitude.** At roughly equal total pilot energy (K·amp²), K = 12 at 0.6 works (100 %) while K = 8 at 0.8 (70 %) and K = 6 at 0.9 (34 %) do not: with few pilots the constellation cannot be matched uniquely. K ≥ 12 is required in this design.
2. **The cost fell from +73…+140 % Watson D (EXP-033, amp 1.0–1.5) to +25 % at K12_a0.6** (+11 % size), with the same core recovery on these 6 clips. The earlier "pilots are expensive" conclusion (H_G4) holds for amp ≥ 1.0 but not for K12_a0.6.
3. **Not shown:** that +25 % in a proxy is invisible to people (no human test); that the result holds on other sources (6 clips, 4 sources, tuned on these clips → EXP-043 replicates on held-out sources and probes lower amplitudes); behaviour under harsher codecs than crf 26–30; mirror + down-scale + strong compression remains weak (2/6).
4. The base arm (α 8) already costs a **×2.3 file size** at the CRF-18 export on these 3-s clips (PSNR_Y 39.6 dB) — the earlier "+7…+40 %" figures belong to α 5–6 on 12-s clips; this is a cost of the marker itself, not of the pilots.

## Decision (pre-registered rule: cheapest arm with core closed-set ≥ 90 %)
**K12_a0.6** becomes the candidate geometry-sync configuration (`embed --pilots 0.6 --pilot-k 12`), still **optional** (geometry robustness costs +25 % proxy D / +11 % size over the plain marker) and pending EXP-043 (held-out sources) and a human visibility test. The EXP-033 setting (amp 1.5) is no longer the recommendation.
