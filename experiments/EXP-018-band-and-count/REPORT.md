# EXP-018 — band and position count at equal, reduced embedding energy

Local H0–H2 only; H3–H5 NOT TESTED. Pre-registered (`config.json`, committed before the run); one run (573 s). Portrait 1080×1920, 3-s clips from 24 s of the user's video, 8 files per cell, floor 0.05, FEC. Every arm has the same nominal energy alpha·√n_pos = 18 (lower than EXP-017's 25.3 so that arms do not saturate). V_rel = analytic visibility proxy (JPEG luminance quantisation weights at the used positions, normalised to mid n_pos 10 / alpha 8 = 1; a crude, unvalidated stand-in for contrast sensitivity).

## Results (exact recovery; mean |z| in parentheses)
| arm | alpha | PSNR_Y | SSIM_Y | size× | V_rel | pooled (32) | 720w@400k | 540w@400k | 360w@400k | crf38 |
|---|---|---|---|---|---|---|---|---|---|---|
| mid n10 | 5.69 | 46.56 | 0.9891 | 1.25 | 0.71 | 0 | 0/8 (3.7) | 0/8 (3.2) | 0/8 (3.4) | 0/8 (3.5) |
| mid n3 | 10.39 | 46.53 | 0.9888 | 1.28 | 0.92 | 11 | 3/8 (4.5) | 6/8 (4.4) | 0/8 (3.9) | 2/8 (3.9) |
| mid n2 | 12.73 | 46.49 | 0.9889 | 1.28 | 0.89 | 14 | 6/8 (4.7) | 8/8 (4.7) | 0/8 (4.0) | 0/8 (4.0) |
| low n3 | 10.39 | 46.53 | 0.9889 | 1.24 | 1.23 | 15 | 2/8 (4.6) | 7/8 (5.3) | 6/8 (4.9) | 0/8 (4.4) |
| **low n2** | 12.73 | 46.51 | 0.9888 | 1.26 | 1.18 | **27** | 7/8 (5.0) | 8/8 (6.2) | 6/8 (4.8) | 6/8 (4.8) |
| very-low n3 | 10.39 | 46.66 | 0.9897 | 1.16 | 1.37 | 0 | 0/8 (4.7) | 0/8 (4.9) | 0/8 (5.1) | 0/8 (4.4) |

Controls: 0/16 unmarked, 0/192 wrong-key detections.

## Verdicts
- **H_B1 supported:** mid n_pos 3 recovers 11/32 versus 0/32 for n_pos 10 at this energy (needed +8).
- **H_B2 supported:** low n_pos 3 recovers 15/32 versus 11/32 for mid n_pos 3 (needed +3).
- **H_B3 (descriptive):** best pooled recovery is the **low band with 2 positions** ((1,2),(2,1)): 27/32 at V_rel 1.18; mid n2 recovers 14/32 at V_rel 0.89. PSNR_Y/SSIM_Y are practically identical across arms (46.5 dB, 0.989), so these metrics do not discriminate; the proxy V does, in the opposite direction to robustness.
- **Warning from the very-low band:** it has the **highest |z| among the three-position arms (4.4–5.1) yet recovers 0/32**: with the near-DC positions (0,1),(1,0) the statistic is dominated by host-signal correlation (bias), not by the mark. mean|z| is therefore **not a safe proxy for recoverability**; exact recovery/BER is the criterion.

## Interpretation and limits
There is a robustness–visibility frontier: at equal energy, lower frequency means more robust but (by the proxy) more visible; mid-band few-position arms sit lower on the proxy. The arms are NOT equal-visibility, so "low n2 is best" holds at equal energy only; an equal-proxy comparison is EXP-019. V is an assumption-level proxy (JPEG quantisation weights, no masking, no viewing conditions); no human or VMAF test exists. 3-s clips, one video, 8 files per cell, generic x264.
