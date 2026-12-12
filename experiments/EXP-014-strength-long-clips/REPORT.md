# EXP-014 — lower strength on 12-s clips

Local H0–H2 only; H3–H5 NOT TESTED. Pre-registered (`config.json`, committed before the run); one run (1015 s). Same 12-s portrait sources as EXP-013 (user video from 24 s; 2 contents × 4 trials = 8 files per cell), 1080×1920, floor 0.05, FEC, ABR delivery profiles.

## Results: exact recovery (mean BER, mean |z|)
| alpha | PSNR_Y | SSIM_Y | size× | 720×1280 @ 800k | 720×1280 @ 400k | 540×960 @ 400k |
|---|---|---|---|---|---|---|
| 4 | 49.0 | 0.9929 | 1.075 | 8/8 (0, z 6.7) | 7/8 (0.018, z 4.5) | 0/8 (0.396, z 3.7) |
| 5 | 48.0 | 0.9916 | 1.120 | 8/8 (0, z 9.3) | 8/8 (0, z 5.6) | 6/8 (0.076, z 4.3) |
| 6 | 47.1 | 0.9901 | 1.169 | 8/8 (0, z 12.4) | 8/8 (0, z 6.8) | 8/8 (0, z 4.9) |
| 8 (EXP-013, 12 s) | n/a | 0.9859 | 1.257 | 8/8 | 8/8 | 8/8 |

Controls: 0/12 unmarked, 0/72 wrong-key detections.

## Verdicts
- **H_E1 supported** (alpha 6: 8/8 at 800k and 8/8 at 400k).
- **H_E2 not supported**: alpha 4 still recovers 7/8 at 720×1280 @ 400k; the lower bound I expected was not reached there. It does fail at 540×960 @ 400k (0/8), so the needed strength depends on the delivery profile, not only on length.
- **H_E3 (descriptive):** on 12-s clips alpha 5–6 is as robust as alpha 8 down to 540×960 @ 400k (alpha 6) and the visual proxies improve: PSNR_Y rises from ≈ 45 dB (alpha 8 on 3-s clips, EXP-010) to 47–49 dB, SSIM_Y 0.990–0.993 and size +7–17 % instead of +26–40 %. (PSNR/SSIM are proxies; no human or VMAF test was done.)

## Interpretation and limits
Evidence accumulation over frames lets a long clip carry a weaker mark. The minimum alpha that passes a given profile therefore depends on the clip length and on the harshest delivery profile assumed. The numbers come from one source video (two derived contents), generic x264 ABR and 8 files per cell; the "strength vs length" rule is a measured tendency on this material, not a law. In particular, the 3-s boundary in earlier experiments does not describe real Reel lengths if the platform encoder resembles this ABR.
