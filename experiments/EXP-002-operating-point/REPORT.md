# EXP-002 — operating point, visibility proxies, QIM diagnostic

Pre-registered: `config.json` (committed before any run, commit "EXP-002: pre-register…"). Evidence stage: **H0–H2 local only**. Nothing here says anything about Instagram (H3–H5 NOT TESTED).
Data: same source video, three new 3-s segments (dev 8–11 s; held-out test 20–23 s and 34–37 s). Test = 176 jobs (11 operating points × 2 segments × 8 trials), 8 transforms, plus controls. Files: `results-dev.jsonl`, `dev-selection.json`, `results-test.jsonl`, `summary-test.json`, `results-table.md`, `visibility-proxies.md`; code `run.py`, `analyze.py`.

## Result table (held-out; exact recovery out of 16; see `results-table.md` for quality columns)
SS = spread spectrum (alpha), QIM = quantisation (delta). Export PSNR_Y / SSIM_Y / size ratio are marked vs unmarked CRF-18 export.

| method | strength | export PSNR_Y | SSIM_Y | size× | crf28 | crf33 | crf36 | scale.75 | scale.75+crf28 | fps24+crf28 | combo | scale.5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ss | 4 | 45.3 | 0.985 | 1.17 | 5 | 0 | 0 | 12 | 0 | 8 | 1 | 0 |
| ss | 5 | 44.0 | 0.981 | 1.22 | 15 | 4 | 0 | 16 | 5 | 16 | 6 | 1 |
| ss | 6 | 42.9 | 0.975 | 1.24 | 16 | 7 | 3 | 16 | 10 | 16 | 11 | 10 |
| ss | 8 | 40.9 | 0.963 | 1.25 | 16 | 16 | 9 | 16 | 16 | 16 | 16 | 16 |
| qim | 24 | 42.4 | 0.952 | 1.23 | 16 | 16 | 8 | 16 | 8 | 16 | 8 | 8 |
| qim | 32 | 40.3 | 0.921 | 1.21 | 16 | 16 | 16 | 16 | 15 | 16 | 16 | 16 |
| qim | 40 | 38.5 | 0.885 | 1.19 | 16 | 16 | 16 | 16 | 16 | 16 | 16 | 16 |

(SS 2, 3 and QIM 16, 48 omitted here; they are in the table file. SS 2–3: 0/16 everywhere.)

## Pre-registered hypotheses
- **H_O1 NOT SUPPORTED.** Dev rule selected SS alpha=5 (4/4 on both target transforms on the dev segment); held-out exact recovery at alpha=5 is 4/16 (crf33) and 5/16 (scale+crf28). The dev selection did not generalise: 4 trials on one segment is too small and the segments differ strongly (alpha=5 crf33: test_C 4/8, test_D 0/8; mean z 8.5 vs 7.3).
- **H_O2 NOT SUPPORTED.** alpha=5 export PSNR_Y 44.0 dB (>=43 met) but size ratio 1.22 (>1.15). Size overhead is 1.06–1.25x even at alpha=2 (PSNR 48 dB), i.e. a CRF-18 export of this dark, flat content is expensive to mark at any strength. Source of the overhead was not isolated.
- **H_O3 SUPPORTED.** QIM delta=24: BER 0.177 (bootstrap CI 0.087–0.266) under scale75+crf28 vs 0.000 under fps24+crf28. The combo failure comes from rescaling + recompression, not frame-rate conversion.
- **H_ctrl** consistent: 0 valid detections in 176 unmarked decodes (Wilson upper 2.1 %) and 0 in 1408 wrong-key decodes (0.27 %).

## What the data say (observed)
1. SS robustness rises steeply between alpha 4 and 8; alpha=8 is the only SS point with 16/16 on all 8 transforms except crf36 (9/16).
2. Many failing cells have low BER (alpha=5 crf33: 1–10 %), yet "exact" requires all 48 bits correct and the code has **no error correction** (CRC only detects). This is a design weakness, not just a strength problem.
3. Strong segment dependence (test_D harder than test_C for SS; for QIM the reverse pattern at scale75+crf28: 8/8 vs 0/8 at delta=24).
4. QIM needs delta>=32 for full robustness but has worse SSIM_Y (0.92) than SS alpha=8 (0.96) at similar PSNR; QIM at 40 gives 38.5 dB.
5. Visibility proxies (`visibility-proxies.md`, pre-codec, first 30 frames): SS alpha=8 mean |d| 1.2, 9.7 % pixels |d|>=3, p99.9 |d|=16; QIM 40: mean 2.3, 37 % pixels >=3. These are proxies; no human test. flat-block statistics equal global ones for QIM (the content is mostly flat dark), so that column does not discriminate here.

## Weaknesses found -> next step
(a) no FEC; (b) equal-weight combination of blocks whose host interference differs greatly; (c) single dev segment selection. Addressed in EXP-003 (soft-decision convolutional code + activity-weighted detection, paired on fixed encodes, new held-out segments).
