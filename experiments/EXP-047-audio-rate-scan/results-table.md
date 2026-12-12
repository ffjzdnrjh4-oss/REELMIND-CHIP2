# EXP-047 results (auto-generated)

tier-1 cells 294, tier-2 cells 84, wrong-key controls 42, unmarked controls 42, null-scale measurements 42

## Exact content-id recovery by retiming (asetrate Hz; r = Hz/48000; eps = 1/r - 1)

| asetrate | r | eps | fixed | rate scan |
|---|---|---|---|---|
| 47938 | 0.998708 | +1.29e-03 | 0/42 (0%) | 35/42 (83%) |
| 47966 | 0.999292 | +7.09e-04 | 0/42 (0%) | 36/42 (86%) |
| 47990 | 0.999792 | +2.08e-04 | 0/42 (0%) | 35/42 (83%) |
| 48000 | 1.000000 | +0.00e+00 | 36/42 (86%) | 36/42 (86%) |
| 48010 | 1.000208 | -2.08e-04 | 0/42 (0%) | 35/42 (83%) |
| 48034 | 1.000708 | -7.08e-04 | 0/42 (0%) | 36/42 (86%) |
| 48062 | 1.001292 | -1.29e-03 | 0/42 (0%) | 32/42 (76%) |
| 47712 | 0.994000 | +6.04e-03 | 0/42 (0%) | 0/42 (0%) |
| 48144 | 1.003000 | -2.99e-03 | 0/42 (0%) | 0/42 (0%) |

| level | codec | fixed at 48000 | rate at 48000 | fixed retimed | rate retimed |
|---|---|---|---|---|---|
| -38 | aac64 | 6/7 (86%) | 6/7 (86%) | 0/42 (0%) | 36/42 (86%) |
| -38 | mp3_64 | 6/7 (86%) | 6/7 (86%) | 0/42 (0%) | 36/42 (86%) |
| -38 | opus24 | 6/7 (86%) | 6/7 (86%) | 0/42 (0%) | 35/42 (83%) |
| -44 | aac64 | 6/7 (86%) | 6/7 (86%) | 0/42 (0%) | 35/42 (83%) |
| -44 | mp3_64 | 6/7 (86%) | 6/7 (86%) | 0/42 (0%) | 34/42 (81%) |
| -44 | opus24 | 6/7 (86%) | 6/7 (86%) | 0/42 (0%) | 33/42 (79%) |

## Hypotheses

- **H_V1** retimed tier-1 (252 cells): rate 209/252 (83%), relative to its own 48000 recovery 36/42 = 0.97 (>= 0.90); fixed 0/252 (0%) (<= 25%) -> **supported**
- **H_V2** no harm at 48000 (42 cells): rate 36 vs fixed 36 (rate >= fixed - 2) -> **supported**
- **H_V3** controls: rate false detections 0/84 (fixed 0); true-key/decoy z-rms ratio on unmarked (matched search) 1.00 over 42 measurements (0.9-1.15) -> **supported**
- **H_V4** median decode time: fixed 2.1 s, rate 3.6 s (ratio 1.67; <= 3) -> **supported**
- **H_V5** eps accuracy among 209 retimed exact recoveries: |eps_est - eps_true| <= 3e-5 in 100% (>= 90%); median error 2.2e-06, max 1.2e-05 -> **supported**
- **H_V6** (descriptive) tier-2 (eps +0.6 % / -0.3 %): rate 0/84 (0%), fixed 0/84 (0%)
- wrong-id valid decodes (either variant): 0

rate-scan failures among retimed tier-1 cells (43): [('speech_a', -38, 'opus24', 47990), ('speech_a', -44, 'opus24', 47938), ('speech_a', -44, 'opus24', 48062), ('speech_b', -44, 'mp3_64', 48010), ('tonal', -44, 'aac64', 48062), ('tonal', -44, 'mp3_64', 48062), ('tonal', -44, 'opus24', 48062), ('pink', -38, 'aac64', 47938), ('pink', -38, 'mp3_64', 47938), ('pink', -38, 'opus24', 47938), ('pink', -38, 'aac64', 47966), ('pink', -38, 'mp3_64', 47966), ('pink', -38, 'opus24', 47966), ('pink', -38, 'aac64', 47990), ('pink', -38, 'mp3_64', 47990), ('pink', -38, 'opus24', 47990), ('pink', -38, 'aac64', 48010), ('pink', -38, 'mp3_64', 48010), ('pink', -38, 'opus24', 48010), ('pink', -38, 'aac64', 48034), ('pink', -38, 'mp3_64', 48034), ('pink', -38, 'opus24', 48034), ('pink', -38, 'aac64', 48062), ('pink', -38, 'mp3_64', 48062), ('pink', -38, 'opus24', 48062), ('pink', -44, 'aac64', 47938), ('pink', -44, 'mp3_64', 47938), ('pink', -44, 'opus24', 47938), ('pink', -44, 'aac64', 47966), ('pink', -44, 'mp3_64', 47966), ('pink', -44, 'opus24', 47966), ('pink', -44, 'aac64', 47990), ('pink', -44, 'mp3_64', 47990), ('pink', -44, 'opus24', 47990), ('pink', -44, 'aac64', 48010), ('pink', -44, 'mp3_64', 48010), ('pink', -44, 'opus24', 48010), ('pink', -44, 'aac64', 48034), ('pink', -44, 'mp3_64', 48034), ('pink', -44, 'opus24', 48034)]
