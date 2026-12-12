# EXP-048 results (auto-generated)

rows 380, geometric decodes 300, controls 60, errors 0

## Closed-set hit by arm and sync frames (core = 8 transforms x 5 clips = 40; hard = 2 x 5 = 10)

| arm | sync | core | hard |
|---|---|---|---|
| K12_a0.6 | 60 | 40/40 (100%, CI 91-100%) | 8/10 (80%, CI 49-94%) |
| K12_a0.6 | 200 | 40/40 (100%, CI 91-100%) | 9/10 (90%, CI 60-98%) |
| K12_a0.45 | 60 | 37/40 (92%, CI 80-97%) | 6/10 (60%, CI 31-83%) |
| K12_a0.45 | 200 | 39/40 (98%, CI 87-100%) | 7/10 (70%, CI 40-89%) |
| K12_a0.3 | 60 | 33/40 (82%, CI 68-91%) | 3/10 (30%, CI 11-60%) |
| K12_a0.3 | 200 | 34/40 (85%, CI 71-93%) | 4/10 (40%, CI 17-69%) |

## Per transform (closed-set hit, 5 clips)

| transform | K12_a0.6 s60 | K12_a0.6 s200 | K12_a0.45 s60 | K12_a0.45 s200 | K12_a0.3 s60 | K12_a0.3 s200 |
|---|---|---|---|---|---|---|
| hflip | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| rot180 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| rot90 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| rot_p2 | 5/5 | 5/5 | 4/5 | 5/5 | 4/5 | 5/5 |
| rot_m5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 | 5/5 |
| scale0.8_pad | 5/5 | 5/5 | 3/5 | 4/5 | 3/5 | 3/5 |
| zoom1.25 | 5/5 | 5/5 | 5/5 | 5/5 | 4/5 | 4/5 |
| screen_record | 5/5 | 5/5 | 5/5 | 5/5 | 2/5 | 2/5 |
| rot3_s0.9_crf30 | 4/5 | 5/5 | 4/5 | 5/5 | 3/5 | 3/5 |
| mirror_s0.75_crf33 | 4/5 | 4/5 | 2/5 | 2/5 | 0/5 | 1/5 |

## Cost (relative to the base arm on the same clips; unvalidated proxies)

| arm | mean Watson D | dD | size ratio | dSize | SSIM_Y p5 | PSNR_Y |
|---|---|---|---|---|---|---|
| base | 5.05 | +0% | 1.56 | +0% | 0.851 | 37.7 |
| K12_a0.6 | 6.11 | +21% | 1.66 | +6% | 0.814 | 36.7 |
| K12_a0.45 | 5.65 | +12% | 1.62 | +4% | 0.831 | 37.1 |
| K12_a0.3 | 5.31 | +5% | 1.58 | +2% | 0.843 | 37.4 |

## Hypotheses

- **H_L1** K12_a0.6, sync 200: core 40/40 (>= 36/40) -> **supported**
- **H_L2** more sync frames: summed over the three arms (core + hard, 50 cells each) sync 200 minus sync 60 = +6 (>= +6) -> **supported**
- **H_L3** lower amplitude suffices (sync 200, core >= 36/40): ['K12_a0.45'] -> **supported**
- **H_L5** controls: 60 unmarked decodes, accepted 0; extra-decoy null accepts 0/120 -> **supported**
- median decode time 13 s; sync-not-found rate: K12_a0.6 s60 0/50, K12_a0.6 s200 1/50, K12_a0.45 s60 4/50, K12_a0.45 s200 3/50, K12_a0.3 s60 9/50, K12_a0.3 s200 9/50

**Recommendation by the pre-registered rule:** pilot arm for clips >= 8 s: K12_a0.45; default --sync-frames: 200
