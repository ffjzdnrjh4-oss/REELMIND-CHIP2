# EXP-020 — does the 2–3 position mid band generalise to other content classes?

Local H0–H2 only; H3–H5 NOT TESTED. Pre-registered (`config.json`, committed before the run); one run (253 s). 1280×720 contents from EXP-005 (real_dark, real_inverted from the user's video; synthetic mandelbrot, testsrc2, cellauto), 3-s clips, 3 trials each = 15 files per arm and transform, floor 0.05, FEC. Arms at equal analytic visibility proxy V_rel = 1 (as EXP-019): mid n_pos 10 / alpha 8, n_pos 3 / 11.25, n_pos 2 / 14.35. (Note: the first analysis print used a wrong denominator, "/36"; the correct one is 60 per arm. Counts are unchanged.)

## Results (exact recovery)
| arm | PSNR_Y | SSIM_Y | size× | pooled (60) | crf33 | crf36 | crf38 | 0.5× + crf23 |
|---|---|---|---|---|---|---|---|---|
| mid n10 (α8) | 39.88 | 0.9839 | 2.15 | 44 | 12/15 | 10/15 | 7/15 | 15/15 |
| mid n3 (α11.25) | 41.29 | 0.9882 | 1.79 | 39 | 12/15 | 9/15 | 3/15 | 15/15 |
| mid n2 (α14.35) | 41.02 | 0.9876 | 1.81 | 46 | 12/15 | 10/15 | 9/15 | 15/15 |

By content (n10 / n3 / n2, of 12): real_dark 11/11/12; real_inverted 11/9/12; mandelbrot 12/10/11; testsrc2 7/6/8; cellauto 3/3/3.
Controls: 0/40 unmarked, 0/180 wrong-key detections.

## Verdicts
- **H_C1 supported (modestly):** n_pos 2 recovers 46/60 versus 44/60 for n_pos 10 (non-inferiority bound −3 met) and does better on 3 contents (real_dark, real_inverted, testsrc2), worse on one (mandelbrot, 11 vs 12). The difference is within what 15 files per cell can resolve.
- **H_C2 (descriptive):** the clear gains of EXP-019 (26/36 vs 13/36) were obtained under starved ABR delivery of portrait footage; here, under CRF re-encodes of landscape footage, robustness is about equal, and the visible benefit is cost: **PSNR_Y +1.1–1.4 dB, SSIM_Y +0.004, file size 1.81× instead of 2.15× the unmarked export.** n_pos 3 does *not* behave monotonically (39/60, worst at crf38: 3/15), so a conclusion "fewer positions is always better" is not supported; n_pos 2 is the best of the three here, n_pos 3 the worst, possibly by chance at this sample size.
- cellauto (high-frequency noise texture) stays at 3/12 for every arm; the choice of band does not rescue content that cannot carry the mark.

## Limits
Synthetic classes are not video footage; real landscape footage comes from one video; 3-s clips; generic x264; the visibility proxy is unvalidated (no human or VMAF test); n=15 per cell. The sizes (1.8–2.2×) are larger than in the portrait experiments because the 1280×720 source clips are encoded at CRF 12 and the marked export at CRF 18 hides less of the mark's cost; do not compare them with portrait numbers.
