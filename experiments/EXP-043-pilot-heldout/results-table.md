# EXP-043 results (auto-generated)

rows 992; geo decodes 656; harness errors/rows with error field 0

## Core set (9 transforms; crop916 only where width >= 1000): closed-set hit per arm

| arm | pooled | landscape | vertical | mean Watson D | dD vs base | size x | dSize | PSNR_Y |
|---|---|---|---|---|---|---|---|---|
| K12_a0.6 | 124/132 (94%, CI 88-97%) | 109/116 (94%, CI 88-97%) | 15/16 (94%, CI 72-99%) | 5.39 | +23% | 1.47 | +5% | 38.2 |
| K12_a0.45 | 114/132 (86%, CI 79-91%) | 99/116 (85%, CI 78-91%) | 15/16 (94%, CI 72-99%) | 4.97 | +13% | 1.43 | +3% | 38.6 |
| K16_a0.45 | 118/132 (89%, CI 83-94%) | 103/116 (89%, CI 82-93%) | 15/16 (94%, CI 72-99%) | 5.16 | +17% | 1.45 | +4% | 38.4 |
| K24_a0.35 | 109/132 (83%, CI 75-88%) | 94/116 (81%, CI 73-87%) | 15/16 (94%, CI 72-99%) | 5.11 | +16% | 1.44 | +4% | 38.5 |

base arm: Watson D 4.40, size ratio 1.39, PSNR_Y 39.2

## Per transform (closed-set hit, all clips)

| transform | K12_a0.6 | K12_a0.45 | K16_a0.45 | K24_a0.35 |
|---|---|---|---|---|
| hflip | 16/16 | 16/16 | 16/16 | 16/16 |
| rot180 | 16/16 | 16/16 | 16/16 | 16/16 |
| rot90 | 16/16 | 15/16 | 16/16 | 16/16 |
| rot_p2 | 16/16 | 15/16 | 15/16 | 15/16 |
| rot_m5 | 16/16 | 15/16 | 15/16 | 13/16 |
| scale0.8_pad | 13/16 | 8/16 | 9/16 | 7/16 |
| zoom1.25 | 16/16 | 16/16 | 16/16 | 14/16 |
| crop916 | 3/4 | 3/4 | 3/4 | 2/4 |
| screen_record | 12/16 | 10/16 | 12/16 | 10/16 |
| rot3_s0.9_crf30 | 11/16 | 8/16 | 12/16 | 8/16 |
| mirror_s0.75_crf33 | 6/16 | 4/16 | 5/16 | 3/16 |

## Per source (core set, closed-set hit)

| source | K12_a0.6 | K12_a0.45 | K16_a0.45 | K24_a0.35 |
|---|---|---|---|---|
| bolt | 17/18 | 17/18 | 17/18 | 17/18 |
| car | 15/16 | 11/16 | 11/16 | 10/16 |
| classroom | 16/18 | 16/18 | 17/18 | 17/18 |
| classroom916 | 8/8 | 8/8 | 8/8 | 8/8 |
| faces | 16/16 | 14/16 | 16/16 | 13/16 |
| fruit | 16/16 | 14/16 | 14/16 | 13/16 |
| fruit916 | 7/8 | 7/8 | 7/8 | 7/8 |
| pbc | 13/16 | 11/16 | 12/16 | 10/16 |
| store | 16/16 | 16/16 | 16/16 | 14/16 |

## Pre-registered hypotheses

- **H_Q1** K12_a0.6 core closed-set 124/132 (94%, CI 88-97%) (>= 90%; falsified < 75%) -> **supported**
- **H_Q2** K12_a0.6 cost: Watson D +23% (<= +40%), size +5% (<= +15%) -> **supported**
- **H_Q3** cheaper arm with core >= 90% and lower D than K12_a0.6: none -> **NOT supported**
- **H_Q4** hard combined cases (closed-set hit): K12_a0.6: rot3_s0.9_crf30 11/16, mirror_s0.75_crf33 6/16; K12_a0.45: rot3_s0.9_crf30 8/16, mirror_s0.75_crf33 4/16; K16_a0.45: rot3_s0.9_crf30 12/16, mirror_s0.75_crf33 5/16; K24_a0.35: rot3_s0.9_crf30 8/16, mirror_s0.75_crf33 3/16
- **H_Q5** controls: 256 unmarked decodes, accepted 0, extra-decoy null accepts 0/384 (Wilson upper 0.60%) -> **supported**
- **H_Q6** K12_a0.6 failures (source, start, transform, sync found): [('car', 2, 'scale0.8_pad', False), ('car', 2, 'rot3_s0.9_crf30', False), ('car', 2, 'mirror_s0.75_crf33', False), ('car', 14, 'rot3_s0.9_crf30', False), ('car', 14, 'mirror_s0.75_crf33', False), ('pbc', 5, 'screen_record', False), ('pbc', 5, 'mirror_s0.75_crf33', False), ('pbc', 30, 'scale0.8_pad', False), ('pbc', 30, 'screen_record', False), ('pbc', 30, 'mirror_s0.75_crf33', False), ('classroom', 4, 'screen_record', True), ('classroom', 20, 'screen_record', True), ('fruit', 5, 'rot3_s0.9_crf30', True), ('fruit', 5, 'mirror_s0.75_crf33', True), ('fruit', 35, 'rot3_s0.9_crf30', True), ('fruit', 35, 'mirror_s0.75_crf33', False), ('faces', 5, 'mirror_s0.75_crf33', False), ('faces', 40, 'mirror_s0.75_crf33', False), ('bolt', 18, 'crop916', False), ('bolt', 18, 'mirror_s0.75_crf33', True), ('fruit916', 5, 'scale0.8_pad', False), ('fruit916', 5, 'rot3_s0.9_crf30', True), ('fruit916', 5, 'mirror_s0.75_crf33', False)]
