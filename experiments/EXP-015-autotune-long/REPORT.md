# EXP-015 — autotune on 12-s portrait clips (duration-aware ladder), judged on a disjoint segment

Local H0–H2 only; H3–H5 NOT TESTED. Pre-registered (`config.json`, committed before the run); one run (983 s); 12 units (4 contents × 3 trials). Preflight on a 12-s segment (profiles abr_720w_800k, abr_540w_400k, x264_crf33; ladder α 4/5/6/8 @0.05, 8 and 12 @0.35; margin 0); judged on a different 12-s segment through abr_720w_400k, abr_540w_800k, x264_crf36 and fps24_crf28. 720×1280 canvas.

## Results (held-out exact over 4 transforms per unit)
| content | fixed α8/0.05 | autotune (chosen) | SSIM_Y fixed → autotune | size× fixed → autotune |
|---|---|---|---|---|
| real_portrait | 12/12 | 9/12 (α4 in all 3 units, 1 rung) | 0.980 → 0.990 | 1.30 → 1.11 |
| real_portrait_inv | 12/12 | 9/12 (α4) | 0.980 → 0.990 | 1.29 → 1.11 |
| testsrc2 | 9/12 | 6/12 (α4, α6, α4) | 0.9905 → 0.9951 | 1.10 → 1.04 |
| gradients | 0/12 | 9/12 (α8/0.35 in all 3 units, 5 rungs) | 0.9997 → 0.976 | 1.01 → 2.98 |

All failures of the autotune arm on the real contents and testsrc2 are the **x264_crf36** transform (0/3 in every case; testsrc2 also fails abr_720w_400k, exactly as the fixed arm does). Mean |z| for the real contents at crf36 was about 4.4 (other transforms 8–13).

## Verdicts
- **H_L1 not supported:** pooled held-out recovery is 33/48 (68.8 %) for both arms, i.e. below the 90 % criterion; the equal totals hide opposite effects (autotune +9 on gradients, −3 on each of the other three contents).
- **H_L2 supported:** on the real contents the chosen α is 4 (≤ 6) and mean SSIM_Y rises from 0.9803 to 0.9902.
- **H_L3 untestable:** no unit was labelled unsafe, because 12 s of gradients is passable at α8/floor 0.35 (the 3-s experiments in EXP-006/011 labelled it unsafe).

## Diagnosis (stated as a finding, not tuned away)
The preflight accepted α4 because none of its three profiles was harsher than what α4 survives; the held-out set contained x264_crf36, which is harsher than the preflight's x264_crf33 and which α4 does not survive. The procedure is only as protective as the harshest profile in its list: for real clips the weakest setting that passes the list sits right at the cliff of an adjacent, slightly harsher profile (FEC makes failure abrupt, EXP-003). EXP-011 included crf36 in its preflight and did not show this. This is a coverage gap in the pre-registered profile set; no re-tuning was done inside this experiment. A follow-up with a harsher profile set and an independent held-out set is a new pre-registered round (EXP-016).

## Limits
12 units; the real contents are derived from one video; gradients and testsrc2 are synthetic; two held-out transforms (crf36, abr_720w_400k) dominate the failures; generic ffmpeg. Controls: 0/32 unmarked and 0/96 wrong-key false detections.
