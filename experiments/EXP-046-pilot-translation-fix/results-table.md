# EXP-046 results (auto-generated)

rows 1240; paired geo decodes 984; harness errors 0

## Paired old (N=3) vs new (N=24) estimator, closed-set hit, all 11 transforms

| arm | n | old | new | new-only | old-only | McNemar p |
|---|---|---|---|---|---|---|
| K12_a0.6 | 164 | 141 | 143 | 2 | 0 | 0.5 |
| K12_a1.0 | 164 | 154 | 157 | 3 | 0 | 0.25 |
| K12_a1.5 | 164 | 158 | 161 | 3 | 0 | 0.25 |
| **pooled** | 492 | 453 | 461 | 8 | 0 | 0.00781 |

## Core set (9 transforms; crop916 only where width >= 1000): closed-set hit per arm and estimator

| arm | old | new | mean Watson D | dD vs base | size x | dSize |
|---|---|---|---|---|---|---|
| K12_a0.6 | 122/132 (92%, CI 87-96%) | 123/132 (93%, CI 88-96%) | 5.43 | +23% | 1.46 | +5% |
| K12_a1.0 | 129/132 (98%, CI 94-99%) | 130/132 (98%, CI 95-100%) | 6.98 | +59% | 1.57 | +13% |
| K12_a1.5 | 129/132 (98%, CI 94-99%) | 130/132 (98%, CI 95-100%) | 9.26 | +111% | 1.69 | +21% |

base arm (no pilots): Watson D 4.40, size ratio 1.39

## Per transform (closed-set hit old -> new, all clips)

| transform | K12_a0.6 | K12_a1.0 | K12_a1.5 |
|---|---|---|---|
| hflip | 16 -> 16 /16 | 16 -> 16 /16 | 16 -> 16 /16 |
| rot180 | 16 -> 16 /16 | 16 -> 16 /16 | 16 -> 16 /16 |
| rot90 | 16 -> 16 /16 | 16 -> 16 /16 | 16 -> 16 /16 |
| rot_p2 | 16 -> 16 /16 | 16 -> 16 /16 | 16 -> 16 /16 |
| rot_m5 | 16 -> 16 /16 | 16 -> 16 /16 | 16 -> 16 /16 |
| scale0.8_pad | 11 -> 11 /16 | 16 -> 16 /16 | 16 -> 16 /16 |
| zoom1.25 | 16 -> 16 /16 | 16 -> 16 /16 | 16 -> 16 /16 |
| crop916 | 2 -> 2 /4 | 3 -> 3 /4 | 3 -> 3 /4 |
| screen_record | 13 -> 14 /16 | 14 -> 15 /16 | 14 -> 15 /16 |
| rot3_s0.9_crf30 | 11 -> 12 /16 | 15 -> 16 /16 | 15 -> 16 /16 |
| mirror_s0.75_crf33 | 8 -> 8 /16 | 10 -> 11 /16 | 14 -> 15 /16 |

## Per source (core set, closed-set hit old -> new)

| source | K12_a0.6 | K12_a1.0 | K12_a1.5 |
|---|---|---|---|
| bolt | 16 -> 16 /18 | 17 -> 17 /18 | 17 -> 17 /18 |
| car | 15 -> 15 /16 | 16 -> 16 /16 | 16 -> 16 /16 |
| classroom | 16 -> 17 /18 | 16 -> 17 /18 | 16 -> 17 /18 |
| classroom916 | 8 -> 8 /8 | 8 -> 8 /8 | 8 -> 8 /8 |
| faces | 16 -> 16 /16 | 16 -> 16 /16 | 16 -> 16 /16 |
| fruit | 15 -> 15 /16 | 16 -> 16 /16 | 16 -> 16 /16 |
| fruit916 | 7 -> 7 /8 | 8 -> 8 /8 | 8 -> 8 /8 |
| pbc | 13 -> 13 /16 | 16 -> 16 /16 | 16 -> 16 /16 |
| store | 16 -> 16 /16 | 16 -> 16 /16 | 16 -> 16 /16 |

## Hypotheses
- **H_R1** no harm: pooled new 461 vs old 453 of 492 (new >= old - 2); per arm K12_a0.6 143 vs 141, K12_a1.0 157 vs 154, K12_a1.5 161 vs 158 -> **supported**
- **H_R2** gain: new-only 8, old-only 0 (needs new-only >= old-only + 4), exact McNemar p = 0.00781 -> **supported**
- **H_R3** K12_a0.6 core closed-set with the new estimator 123/132 (93%, CI 88-96%) (old 122) (>= 90%; falsified < 75%) -> **supported**
- **H_R4** classroom screen_record, K12_a1.5: old 0/2, new 1/2 (needs new 2/2) -> **NOT supported**
- **H_R5** controls (new estimator): 192 unmarked decodes, accepted 0, extra-decoy null accepts 0/240 (Wilson upper 0.88%) -> **supported**
- **H_R6** median decode wall time old 10.9 s, new 11.1 s, ratio 1.02 (<= 1.3) -> **supported** (wall time under shared-CPU load, indicative only)

K12_a0.6 failures with the new estimator (source, start, transform): [('bolt', 3, 'crop916'), ('bolt', 18, 'crop916'), ('bolt', 18, 'mirror_s0.75_crf33'), ('car', 2, 'mirror_s0.75_crf33'), ('car', 2, 'rot3_s0.9_crf30'), ('car', 2, 'scale0.8_pad'), ('car', 14, 'mirror_s0.75_crf33'), ('car', 14, 'rot3_s0.9_crf30'), ('classroom', 4, 'screen_record'), ('faces', 40, 'mirror_s0.75_crf33'), ('fruit', 5, 'mirror_s0.75_crf33'), ('fruit', 5, 'rot3_s0.9_crf30'), ('fruit', 5, 'scale0.8_pad'), ('fruit', 35, 'mirror_s0.75_crf33'), ('fruit916', 5, 'mirror_s0.75_crf33'), ('fruit916', 5, 'rot3_s0.9_crf30'), ('fruit916', 5, 'scale0.8_pad'), ('pbc', 5, 'mirror_s0.75_crf33'), ('pbc', 5, 'scale0.8_pad'), ('pbc', 5, 'screen_record'), ('pbc', 30, 'scale0.8_pad')]
Cells the old estimator recovered and the new one lost: []
