# EXP-049 results (auto-generated)

rows 305; paired geo decodes 240; harness errors 0

## Paired N=24 vs N=128, closed-set hit, all transforms

| arm | n | N=24 | N=128 | n128-only | n24-only | exact McNemar p |
|---|---|---|---|---|---|---|
| K12_a0.6 | 40 | 34 | 34 | 0 | 0 | 1 |
| K12_a0.45 | 40 | 23 | 23 | 0 | 0 | 1 |
| K12_a1.0 | 40 | 37 | 37 | 0 | 0 | 1 |
| **pooled** | 120 | 94 | 94 | 0 | 0 | 1 |

## Core set (crop916 only where width >= 1000): closed-set hit per arm and setting

| arm | N=24 | N=128 | mean Watson D | dD vs base | size x | dSize |
|---|---|---|---|---|---|---|
| K12_a0.6 | 30/32 (94%, CI 80-98%) | 30/32 (94%, CI 80-98%) | 2.94 | +11% | 1.33 | +5% |
| K12_a0.45 | 21/32 (66%, CI 48-80%) | 21/32 (66%, CI 48-80%) | 2.69 | +1% | 1.31 | +3% |
| K12_a1.0 | 32/32 (100%, CI 89-100%) | 32/32 (100%, CI 89-100%) | 3.83 | +44% | 1.39 | +10% |

base arm (no pilots): Watson D 2.65, size ratio 1.27

## Per transform (closed-set hit N=24 -> N=128, all clips)

| transform | K12_a0.6 | K12_a0.45 | K12_a1.0 |
|---|---|---|---|
| hflip | 4 -> 4 /4 | 3 -> 3 /4 | 4 -> 4 /4 |
| rot180 | 4 -> 4 /4 | 4 -> 4 /4 | 4 -> 4 /4 |
| rot90 | 4 -> 4 /4 | 3 -> 3 /4 | 4 -> 4 /4 |
| rot_p2 | 4 -> 4 /4 | 3 -> 3 /4 | 4 -> 4 /4 |
| rot_m5 | 4 -> 4 /4 | 3 -> 3 /4 | 4 -> 4 /4 |
| scale0.8_pad | 2 -> 2 /4 | 0 -> 0 /4 | 4 -> 4 /4 |
| zoom1.25 | 4 -> 4 /4 | 4 -> 4 /4 | 4 -> 4 /4 |
| crop916 | 0 -> 0 /0 | 0 -> 0 /0 | 0 -> 0 /0 |
| screen_record | 4 -> 4 /4 | 1 -> 1 /4 | 4 -> 4 /4 |
| rot3_s0.9_crf30 | 2 -> 2 /4 | 2 -> 2 /4 | 3 -> 3 /4 |
| mirror_s0.75_crf33 | 2 -> 2 /4 | 0 -> 0 /4 | 2 -> 2 /4 |

## Per source (core set, N=24 -> N=128)

| source | K12_a0.6 | K12_a0.45 | K12_a1.0 |
|---|---|---|---|
| car | 15 -> 15 /16 | 9 -> 9 /16 | 16 -> 16 /16 |
| pbc | 15 -> 15 /16 | 12 -> 12 /16 | 16 -> 16 /16 |

## Hypotheses
- **H_T1** no harm: pooled N=128 94 vs N=24 94 of 120; per arm K12_a0.6 34 vs 34, K12_a0.45 23 vs 23, K12_a1.0 37 vs 37 -> **supported**
- **H_T2** gain beyond the diagnostic file: n128-only 0, n24-only 0 (excluding classroom@4 screen_record; needs difference >= 2); all discordant cells: 0 vs 0, exact McNemar p = 1 -> **NOT supported**
- **H_T3** classroom@4 screen_record (fresh key): N=24 0/0, N=128 0/0 (needs N=128 3/3) -> **NOT supported**
- **H_T4** controls (N=128): 48 unmarked decodes, accepted 0, extra-decoy null accepts 0/0 (Wilson upper 7.41%) -> **supported**
- **H_T5** median decode wall time N=24 3.8 s, N=128 4.1 s, ratio 1.08 (<= 1.3) -> **supported** (shared-CPU wall time, indicative only)
- **H_T6** K12_a0.45 core closed-set with N=128 21/32 (66%, CI 48-80%) (N=24: 21) (>= 90%; falsified < 75%) -> **FALSIFIED**

**Decision by the pre-registered rule:** N_LOCAL_MAXIMA = 128; lowest arm with core >= 90% under N=128: K12_a0.6

K12_a0.6 failures with N=128 (6): [('car', 2, 'mirror_s0.75_crf33'), ('car', 2, 'rot3_s0.9_crf30'), ('car', 2, 'scale0.8_pad'), ('car', 14, 'mirror_s0.75_crf33'), ('car', 14, 'rot3_s0.9_crf30'), ('pbc', 5, 'scale0.8_pad')]

K12_a0.45 failures with N=128 (17): [('car', 2, 'hflip'), ('car', 2, 'mirror_s0.75_crf33'), ('car', 2, 'rot3_s0.9_crf30'), ('car', 2, 'rot90'), ('car', 2, 'rot_m5'), ('car', 2, 'rot_p2'), ('car', 2, 'scale0.8_pad'), ('car', 2, 'screen_record'), ('car', 14, 'mirror_s0.75_crf33'), ('car', 14, 'rot3_s0.9_crf30'), ('car', 14, 'scale0.8_pad'), ('pbc', 5, 'mirror_s0.75_crf33'), ('pbc', 5, 'scale0.8_pad'), ('pbc', 5, 'screen_record'), ('pbc', 30, 'mirror_s0.75_crf33'), ('pbc', 30, 'scale0.8_pad'), ('pbc', 30, 'screen_record')]

K12_a1.0 failures with N=128 (3): [('car', 2, 'mirror_s0.75_crf33'), ('car', 2, 'rot3_s0.9_crf30'), ('car', 14, 'mirror_s0.75_crf33')]

Cells N=24 recovered and N=128 lost: []
