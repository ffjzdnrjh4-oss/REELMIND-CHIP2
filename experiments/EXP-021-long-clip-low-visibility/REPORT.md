# EXP-021 — 12-s clips at reduced analytic visibility: mid n_pos 2 vs 10 at V_rel 0.5 and 0.35

Local H0–H2 only; H3–H5 NOT TESTED. Pre-registered (`config.json`, committed before the run); one run (1072 s). Portrait 1080×1920, 12-s clips, two contents (real_portrait, real_portrait_b) × 3 trials = 6 files per cell, floor 0.05, FEC, ABR/CRF delivery profiles.

## Results (exact recovery; mean |z|)
| arm | alpha | PSNR_Y | SSIM_Y | size× | V_rel | pooled (24) | 720w@400k | 540w@400k | 360w@400k | crf36 |
|---|---|---|---|---|---|---|---|---|---|---|
| n10 | 4.0 | 48.10 | 0.9916 | 1.115 | 0.50 | 12 | 6/6 | 3/6 | 0/6 | 3/6 |
| n2 | 7.18 | 48.97 | 0.9927 | 1.089 | 0.50 | 10 | 6/6 | 3/6 | 0/6 | 1/6 |
| n10 | 2.8 | 49.51 | 0.9933 | 1.051 | 0.35 | 1 | 0/6 | 0/6 | 0/6 | 1/6 |
| n2 | 5.02 | 49.94 | 0.9937 | 1.041 | 0.35 | 1 | 1/6 | 0/6 | 0/6 | 0/6 |

Controls: 0/16 unmarked, 0/96 wrong-key detections.

## Verdicts
- **H_V1 not supported:** at V_rel 0.5, n_pos 2 recovers 10/24 versus 12/24 for n_pos 10 (needed +4 for n_pos 2). The advantage of few positions seen on 3-s clips at V_rel 1 (EXP-019) does **not** carry over to 12-s clips at half the proxy visibility.
- **H_V2 not supported:** at V_rel 0.35 both arms recover 1/24; a third of the reference proxy visibility is below the working range for these profiles, whatever the band.
- **H_V3 (descriptive):** quality is high in all arms (PSNR_Y 48–50 dB, SSIM_Y 0.992–0.994, size +4…+12 %) but only the V_rel 0.5 arms recover at the milder profiles (720w@400k 6/6); 540w@400k is half-recovered and 360w@400k, crf36 are not reliably passed.

## Implication
The n_pos-2 recommendation of EXP-019/020 must be restricted to the regime where it was measured (3-s clips, V_rel 1, starved ABR/very harsh CRF). It is not a general improvement; for 12-s clips n_pos 10 at alpha 5–6 (EXP-014) is at least as good, and the lower bound of the usable strength lies at about half the V_rel of alpha 8 / n_pos 10 for the profile set used. Limits: 6 files per cell, two contents from one video, one profile family; the visibility proxy is an unvalidated assumption.
