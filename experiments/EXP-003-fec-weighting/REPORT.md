# EXP-003 — soft-decision FEC and inverse-energy weighting (SS marker)

Pre-registered in `config.json` (commit "EXP-003: pre-register…") and run once (`run.py`, 48 jobs, 487 s; `results.jsonl`, `summary.json`, `results-table.md`, `analyze.py`). Stage: **H0–H2 local only**; H3–H5 NOT TESTED.
New held-out segments E/F/G/H (5–8, 11–14, 17–20, 23–26 s; none overlap EXP-001/002), 4 trials each, alpha in {4,5,6}, transforms x264_crf33, scale75_crf28, x264_crf36. Raw and FEC variants embed the *same* content id and key, so comparisons are paired (n=16 per cell).

## Exact recovery (of 16), BER of decoded payload in brackets
| alpha | transform | raw, equal weights | raw, inv-energy | FEC, equal | FEC, inv-energy |
|---|---|---|---|---|---|
| 4 | crf33 | 0 | 0 | 2 | 4 |
| 4 | scale75+crf28 | 0 | 4 | 10 | 7 |
| 5 | crf33 | 1 | 4 | 8 | 7 |
| 5 | scale75+crf28 | 2 | 5 | 13 | 15 |
| 5 | crf36 | 0 | 0 | 0 | 0 |
| 6 | crf33 | 3 | 4 | **14** | 12 |
| 6 | scale75+crf28 | 8 | 8 | **16** | 16 |
| 6 | crf36 | 0 | 0 | 5 | 3 |
(alpha 4 crf36 is 0 in all four; full table with BER in `results-table.md`.)

## Pre-registered hypotheses
- **H_F1 SUPPORTED.** alpha=5, crf33+scale75_crf28 pooled, equal weights: FEC exact where raw not = 18 clips, reverse = 0, exact McNemar p = 1e-5. Same direction at alpha=4 (12 vs 0) and alpha=6 (19 vs 0). Observed: rate-1/2 K=7 soft Viterbi lifts exact recovery at identical embedding cost (PSNR/SSIM/size equal between modes to 3 digits).
- **H_W1 NOT SUPPORTED (falsified as stated).** Inverse-energy weighting did not lower raw BER: alpha=5 mean dBER -0.001 (95% CI -0.023..+0.023); alpha=6 +0.023 (CI +0.003..+0.045, i.e. slightly worse). Under FEC it hurt at CRF33/36 in several cells. Exact-recovery gains of raw+inv_e (e.g. 5 vs 2) are descriptive only and not part of the pre-registered claim. Weighting is therefore **not adopted** (kept as an option, default "none").
- **H_C consistent.** 0 valid detections: unmarked 48 decodes per variant (Wilson upper 7.4 %), wrong key 288 per variant (1.3 %). CRC-16 gives ~2^-16 per decode; FEC does not raise the false-positive rate empirically at this sample size, but 288 decodes cannot show a 1e-4 rate.

## Observations / caveats
- FEC exhibits a threshold ("cliff") behaviour: when the Viterbi decoder fails, payload BER is ~0.3-0.5 (see BER column), unlike raw's graceful degradation. Exact-recovery is the relevant metric for an ID marker.
- CRF36 remains out of reach for alpha<=6 (0-5/16). alpha=8 not run here (EXP-002: 9/16 raw at crf36).
- Size overhead remains 1.23-1.33x vs unmarked CRF-18 export (PSNR_Y 42.5-44.9 dB, SSIM_Y 0.973-0.984). Overhead is the main cost issue; see EXP-004.
- Segments E-H share the source video; trials within a segment share host content, so cells are not fully independent.
- Generic ffmpeg transforms only. Nothing here concerns Instagram.
