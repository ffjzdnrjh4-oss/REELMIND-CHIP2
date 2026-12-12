# EXP-016 — autotune on 12-s clips with harsher preflight profiles (follow-up round to EXP-015)

Local H0–H2 only; H3–H5 NOT TESTED. Pre-registered (`config.json`, committed before the run) as a new round after EXP-015's diagnosis; one run (974 s); 9 units (real_portrait, real_portrait_inv, testsrc2 × 3 trials), 720×1280, preflight profiles abr_720w_800k + abr_540w_400k + **x264_crf36**, held-out transforms that share nothing with the preflight set: abr_720w_400k, x264_crf28_twice, scale_0.5_crf23 (milder or different) and x264_crf38 (harsher).

## Results (held-out exact, 3 trials per cell)
| content | arm | abr_720w_400k | crf28_twice | scale0.5_crf23 | crf38 | SSIM_Y | size× |
|---|---|---|---|---|---|---|---|
| real_portrait | fixed α8 | 3/3 | 3/3 | 3/3 | 2/3 | 0.9802 | 1.30 |
| real_portrait | autotune (α5, 6, 6) | 3/3 | 3/3 | 3/3 | 0/3 | 0.9868 | 1.19 |
| real_portrait_inv | fixed α8 | 3/3 | 3/3 | 3/3 | 3/3 | 0.9802 | 1.30 |
| real_portrait_inv | autotune (α6, 6, 4) | 3/3 | 3/3 | 3/3 | 1/3 | 0.9874 | 1.18 |
| testsrc2 | fixed α8 | 0/3 | 3/3 | 3/3 | 1/3 | 0.9904 | 1.10 |
| testsrc2 | autotune (α8, 6, 8) | 0/3 | 3/3 | 3/3 | 1/3 | 0.9914 | 1.09 |

Controls: 0/24 unmarked, 0/72 wrong-key detections.

## Verdicts
- **H_P1 not supported:** autotune's mild-transform recovery is 24/27 = 0.889, equal to fixed (0.889). All three misses are testsrc2 × abr_720w_400k, which the fixed α8 arm misses too; on the real contents autotune is 18/18 on the mild transforms, as the fixed arm is.
- **H_P2 not supported:** chosen α on real contents was 4, 5, 6, 6, 6, 6; the criterion "all ≥ 5" failed because one unit still accepted α4 (the other part of the criterion held: mean SSIM_Y 0.9871 vs 0.9802, +0.007).
- **H_P3 (descriptive):** on x264_crf38 autotune recovers 2/9 against 6/9 for fixed α8.

## What this shows
With crf36 in the preflight list the selected strength moved up (EXP-015's α4 on all real units became α4–6) and no longer fails the held-out transforms that sit at or below the profile list. Everything harsher than the list is lost: the procedure buys visual quality by removing the margin that α8 had, exactly up to the harshest preflight profile. This is a trade-off, not a free gain: whether to give up the margin (+0.007 SSIM_Y, −0.11 size ratio) or keep α8 depends on how harsh a delivery path must be survived, which is unknown for any platform here. The decision is the owner's; the preflight list is the explicit statement of that requirement.

## Limits
9 units, three contents (two derived from one video), 3 trials each, generic ffmpeg, local only. The testsrc2 failure at abr_720w_400k (while 540w@400k passes in preflight) shows that profile ordering by "severity" is not monotone for every content.
