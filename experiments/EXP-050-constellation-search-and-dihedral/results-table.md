# EXP-050 results (auto-generated)

rows 1341; pilot-arm decodes 984; dihedral decodes 181; harness errors 0

## Closed-set hit by estimator config (pilot arms, all transforms; paired)

| arm | n | c24 | c128 | c128h | c128 vs c24 (new/old-only, p) | c128h vs c128 (new/old-only, p) |
|---|---|---|---|---|---|---|
| K12_a0.6 | 164 | 147 | 148 | 152 | 1/0, p=1 | 4/0, p=0.125 |
| K12_a1.0 | 164 | 157 | 158 | 159 | 1/0, p=1 | 1/0, p=1 |
| **pooled** | 328 | 304 | 306 | 311 | 2/0, p=0.5 | 5/0, p=0.0625 |

## Core set (crop916 only where width >= 1000) and hard set, c128h, and the final route (c128h, else dihedral)

| arm | core c24 | core c128h | core final | hard c24 | hard c128h | hard final | mean Watson D | dD | size x | dSize |
|---|---|---|---|---|---|---|---|---|---|---|
| K12_a0.6 | 124/132 (94%, CI 88-97%) | 129/132 (98%, CI 94-99%) | 129/132 (98%, CI 94-99%) | 23/32 | 23/32 | 28/32 | 5.44 | +24% | 1.47 | +5% |
| K12_a1.0 | 130/132 (98%, CI 95-100%) | 132/132 (100%, CI 97-100%) | 132/132 (100%, CI 97-100%) | 27/32 | 27/32 | 32/32 | 7.03 | +60% | 1.58 | +13% |

base arm (no pilots): Watson D 4.40, size ratio 1.39

## Per transform (closed-set hit c24 -> c128h -> final route, both pilot arms summed)

| transform | K12_a0.6 | K12_a1.0 |
|---|---|---|
| hflip | 16 -> 16 -> 16 /16 | 16 -> 16 -> 16 /16 |
| rot180 | 16 -> 16 -> 16 /16 | 16 -> 16 -> 16 /16 |
| rot90 | 16 -> 16 -> 16 /16 | 16 -> 16 -> 16 /16 |
| rot_p2 | 16 -> 16 -> 16 /16 | 16 -> 16 -> 16 /16 |
| rot_m5 | 15 -> 15 -> 15 /16 | 16 -> 16 -> 16 /16 |
| scale0.8_pad | 12 -> 15 -> 15 /16 | 15 -> 16 -> 16 /16 |
| zoom1.25 | 16 -> 16 -> 16 /16 | 16 -> 16 -> 16 /16 |
| crop916 | 4 -> 4 -> 4 /4 | 4 -> 4 -> 4 /4 |
| screen_record | 13 -> 15 -> 15 /16 | 15 -> 16 -> 16 /16 |
| rot3_s0.9_crf30 | 13 -> 13 -> 13 /16 | 16 -> 16 -> 16 /16 |
| mirror_s0.75_crf33 | 10 -> 10 -> 15 /16 | 11 -> 11 -> 16 /16 |

## Pilot-free dihedral route on the base arm (alpha 8, no pilots in the file)

| transform | closed-set hit | op chosen (counts) |
|---|---|---|
| hflip | 16/16 | {'hflip': 16} |
| rot180 | 16/16 | {'rot180': 16} |
| rot90 | 16/16 | {'rot90': 16} |
| rot_p2 | 0/16 | {} |
| rot_m5 | 0/16 | {} |
| scale0.8_pad | 0/16 | {} |
| zoom1.25 | 0/16 | {} |
| crop916 | 0/4 | {} |
| screen_record | 0/16 | {} |
| rot3_s0.9_crf30 | 0/16 | {} |
| mirror_s0.75_crf33 | 15/16 | {'hflip': 15} |

## Dihedral route on the pilot-arm cells that c128h does not recover

| transform | cells failed by c128h (both arms) | recovered by the dihedral route |
|---|---|---|
| hflip | 0 | 0 |
| rot180 | 0 | 0 |
| rot90 | 0 | 0 |
| rot_p2 | 0 | 0 |
| rot_m5 | 1 | 0 |
| scale0.8_pad | 1 | 0 |
| zoom1.25 | 0 | 0 |
| crop916 | 0 | 0 |
| screen_record | 1 | 0 |
| rot3_s0.9_crf30 | 3 | 0 |
| mirror_s0.75_crf33 | 11 | 10 |

## Hypotheses
- **H_U1** no harm of N=128: pooled c128 306 vs c24 304 of 328; per arm K12_a0.6 148 vs 147, K12_a1.0 158 vs 157 -> **supported**
- **H_U2** constellation search: c128h 311 vs c128 306 (+5, needs >= +5; cells lost 0), exact McNemar p = 0.0625 -> **supported**
- **H_U3** dihedral route on mirror_s0.75_crf33 cells that c128h fails: 10 of 11 recovered (needs >= 8) -> **supported**
- **H_U4** pilot-free flips (base arm, dihedral): 63/64 (98%, CI 92-100%) over hflip, rot180, rot90, mirror_s0.75_crf33 (>= 90%; falsified < 75%) -> **supported**
- **H_U5** controls: 128 unmarked decodes (64 pilot route, 64 dihedral route), accepted 0, extra-decoy null accepts 0/2160 (Wilson upper 0.17%); pilot route reported `sync` on 14/64 unmarked files -> **supported**
- **H_U6** median (estimate + decode) wall time c24 9.2 s, c128 9.2 s, c128h 9.0 s; c128h/c24 = 0.97 (<= 1.3) -> **supported** (shared-CPU wall time, indicative only; dihedral route median 5.8 s)
- **H_U7** classroom@4 screen_record: c24 0/2, c128 2/2, c128h 2/2 (needs c128 2/2) -> **supported**

**Decision by the pre-registered rule:** N_LOCAL_MAXIMA = 128; constellation-search fallback enabled by default; dihedral route stays opt-in (--dihedral); H_U3/H_U4 hold: document the pilot-free flip route as the recommended answer to mirror / 90-degree rotation

K12_a0.6: cells not recovered by the final route (7): [('car', 2, 'rot3_s0.9_crf30'), ('car', 2, 'rot_m5'), ('car', 14, 'rot3_s0.9_crf30'), ('fruit', 5, 'rot3_s0.9_crf30'), ('fruit916', 5, 'mirror_s0.75_crf33'), ('pbc', 30, 'scale0.8_pad'), ('pbc', 30, 'screen_record')]

K12_a1.0: cells not recovered by the final route (0): []

Cells c24 recovered and c128h lost: []
