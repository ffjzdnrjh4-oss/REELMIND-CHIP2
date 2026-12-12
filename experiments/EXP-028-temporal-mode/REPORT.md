# EXP-028 — temporal mode: static pattern vs per-frame pseudo-random sign ("pn")

Local H0–H2 only; H3–H5 NOT TESTED; **visibility not tested** (the motivation for pn — flicker averaging — is untested because there is no human viewing test or VMAF). Pre-registered (`config.json`, committed before the run); one run (209 s). Portrait 1080×1920, 3-s clips, alpha 8 / n_pos 10 / floor 0.05 / FEC, 2 contents × 4 trials = 8 files per cell.

## Results (exact recovery, mean BER, mean |z|)
| temporal | PSNR_Y | SSIM_Y | size× | 720w @400k | 540w @400k | x264 crf36 | 24 fps + crf28 |
|---|---|---|---|---|---|---|---|
| static | 44.30 | 0.9830 | 1.41 | 7/8 (0.018, z 4.6) | 3/8 (0.115, z 4.1) | 7/8 (0.003, z 4.7) | 8/8 (0.000, z 16.8) |
| pn | 44.24 | 0.9830 | 1.50 | 7/8 (0.008, z 1.3) | 6/8 (0.062, z 1.3) | 8/8 (0.000, z 1.5) | 3/8 (0.208, z 1.6) |
Controls: 0/16 unmarked, 0/64 wrong-key detections.

## Verdicts
- **H_T1 not supported** (I had predicted pn would not be more robust): over the three non-fps transforms pn recovers 21/24 vs 17/24 for static (+4; within what n = 8 per cell can resolve, but not the predicted ≤ +2). Mean BER is lower for pn on all three.
- **H_T2 not supported, by one file:** under frame-rate conversion pn recovers 3/8 (BER 0.21) against 8/8 for static; the threshold I set was ≤ 2/8. Frame dropping misaligns the sign sequence for part of the clip, so pn is clearly the more fragile mode against retiming.
- **H_T3 (descriptive):** pn costs +6.5 % file size (1.50 vs 1.41); PSNR_Y/SSIM_Y are equal. The mean |z| statistic is not comparable between modes (≈ 1.3 for pn vs 4–17 for static) although recovery is comparable: |z| must not be used as a recoverability measure across designs.

## Decision
Keep **static** as the default: equal measured quality, smaller files, and robust to frame-rate conversion; pn may have a small robustness edge on starved bitrates (not established at n = 8) but its only motivation (lower visibility) is unmeasured, and it is fragile when the platform changes the frame rate. Re-evaluate pn only together with a visibility test.

## Limits
8 files per cell, one source video, 3-s clips, generic x264; the pn "frame index" assumes the first decoded frame is frame 0 of the marked clip (no search for a start offset).
