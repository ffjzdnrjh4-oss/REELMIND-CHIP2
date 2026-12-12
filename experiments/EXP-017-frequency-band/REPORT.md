# EXP-017 — frequency band at equal embedding energy

Local H0–H2 only; H3–H5 NOT TESTED. Pre-registered (`config.json`, committed before the run); one run (412 s). Portrait 1080×1920, 3-s clips from 24 s of the user's video (2 contents × 4 trials = 8 files per cell), floor 0.05, FEC. All arms have the same nominal energy: alpha·√n_pos = 25.3.

## Results: exact recovery (mean BER, mean |z|)
| n_pos (alpha) | PSNR_Y | SSIM_Y | size× | 720w @400k | 540w @400k | x264 crf36 | 0.667× + crf28 |
|---|---|---|---|---|---|---|---|
| 10 (8.0) | 44.30 | 0.9830 | 1.41 | 8/8 (z 4.5) | **2/8** (BER 0.12, z 3.9) | 8/8 (z 4.7) | 8/8 (z 6.7) |
| 6 (10.33) | 44.25 | 0.9827 | 1.42 | 8/8 (z 4.9) | 8/8 (z 4.8) | 8/8 (z 5.7) | 8/8 (z 7.7) |
| 4 (12.65) | 44.18 | 0.9823 | 1.41 | 8/8 (z 5.5) | 8/8 (z 6.1) | 8/8 (z 7.1) | 8/8 (z 8.3) |
| 3 (14.61) | 44.26 | 0.9827 | 1.43 | 8/8 (z 6.1) | 8/8 (z 7.4) | 8/8 (z 8.1) | 8/8 (z 9.3) |

Controls: 0/16 unmarked, 0/128 wrong-key detections.

## Verdicts
- **H_Q1 supported:** pooled over 720w@400k and 540w@400k, n_pos=4 recovers 16/16 versus 10/16 for n_pos=10 (+6 files).
- **H_Q2 supported:** SSIM_Y 0.9823 vs 0.9830 (difference 0.0007, bound 0.005); PSNR_Y within 0.12 dB.
- **H_Q3 (descriptive):** the statistic z rises monotonically as the same energy is concentrated on fewer (and in this ordering lower-frequency) positions: at 540w@400k from 3.9 (n=10) to 7.4 (n=3), at crf36 from 4.7 to 8.1.

## Interpretation and limits
At equal energy and equal PSNR/SSIM, concentrating the mark on the first few positions of the list ((1,3), (3,1), (2,2), …) raises the detection statistic by roughly 1.4–1.9×, because compression removes the higher-index coefficients first and the correlation sums are dominated by the surviving ones. **Not established:** equal PSNR/SSIM is not equal visibility; lower-frequency, higher-amplitude patterns are generally more visible to humans (this repository has no human test, no VMAF), so the gain is a robustness gain at equal *measured* distortion only. The n_pos/alpha pairs also share the same masking gain. 3-s clips, one video, generic x264. Follow-up EXP-018 tests lower-frequency bands, lower energy and an analytic visibility proxy.
