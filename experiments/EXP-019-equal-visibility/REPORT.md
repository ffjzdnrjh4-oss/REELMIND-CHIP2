# EXP-019 — band/position count at equal analytic-visibility proxy (V_rel = 1)

Local H0–H2 only; H3–H5 NOT TESTED. Pre-registered (`config.json`, committed before the run) as the follow-up to EXP-018; one run (530 s). Portrait 1080×1920, 3-s clips, **three contents** (real_portrait and its negative from 24 s, real_portrait_b from a different scene at 8 s) × 3 trials = 9 files per cell, floor 0.05, FEC. alpha per arm chosen so that the analytic proxy V (JPEG luminance quantisation weights at the used positions) equals that of the reference arm mid n_pos 10 / alpha 8.

## Results (exact recovery; mean |z|)
| arm | alpha | PSNR_Y | SSIM_Y | size× | pooled (36) | 720w@400k | 540w@400k | 360w@400k | crf38 |
|---|---|---|---|---|---|---|---|---|---|
| mid n10 | 8.0 | 43.63 | 0.9793 | 1.38 | 13 | 7/9 | 2/9 | 0/9 | 4/9 |
| mid n3 | 11.25 | 45.35 | 0.9852 | 1.31 | 22 | 7/9 | 9/9 | 2/9 | 4/9 |
| **mid n2** | 14.35 | 45.10 | 0.9845 | 1.32 | **26** | 9/9 | 9/9 | 2/9 | 6/9 |
| low n3 | 8.45 | 47.00 | 0.9892 | 1.17 | 9 | 1/9 | 4/9 | 4/9 | 0/9 |
| low n2 | 10.79 | 46.77 | 0.9887 | 1.20 | 18 | 5/9 | 9/9 | 3/9 | 1/9 |

By content (mid n10 / mid n3 / mid n2 / low n3 / low n2): real_portrait 4 / 7 / 9 / 0 / 5 of 12; real_portrait_inv 3 / 6 / 7 / 2 / 3; real_portrait_b 6 / 9 / 10 / 7 / 10.
Controls: 0/24 unmarked, 0/180 wrong-key detections.

## Verdicts
- **H_E1 not supported:** low n2 recovers 18/36 vs 13/36 for mid n10 (+5, needed +6). The result that matters: at equal proxy visibility **mid n2 recovers 26/36 and mid n3 22/36, doubling the reference arm's 13/36**, with 1.5–1.7 dB higher PSNR_Y and +0.005 SSIM_Y.
- **H_E2 not supported:** the low band is not uniformly better than mid n2 (it is worse on two of three contents, equal on the third).
- The low band's advantage in EXP-018 (equal *energy*) disappears at equal *proxy visibility*: it was bought with visibility.

## Decision (measured, local, proxy-conditioned)
Best arm on this material: **mid band, 2–3 positions with alpha ≈ 11–14** (instead of 10 positions at alpha 8). It is now selectable via `--n-pos`/`Params.n_pos` (default left at 10 so earlier results stay reproducible). **Caveats:** the visibility proxy is an assumption (no human or VMAF check; higher per-coefficient amplitude on fewer positions may be more visible locally than the proxy says); 3-s clips, one source video, generic x264; 9 files per cell. An independent confirmation on other videos and on 12-s clips is still open.
