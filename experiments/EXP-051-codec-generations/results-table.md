# EXP-051 results (auto-generated)

rows 240; decodes 176; harness errors 0

## Closed-set and blind recovery per transform (16 clips)

| transform | closed-set | blind exact | median kbps | kbps vs x264_crf28 |
|---|---|---|---|---|
| x265_crf28 | 16/16 (100%, CI 81-100%) | 16/16 | 220 | x0.73 |
| x265_crf34 | 16/16 (100%, CI 81-100%) | 16/16 | 97 | x0.30 |
| svtav1_crf35 | 16/16 (100%, CI 81-100%) | 16/16 | 420 | x1.13 |
| svtav1_crf45 | 16/16 (100%, CI 81-100%) | 16/16 | 172 | x0.42 |
| aom_crf35 | 16/16 (100%, CI 81-100%) | 16/16 | 266 | x0.75 |
| aom_crf45 | 16/16 (100%, CI 81-100%) | 16/16 | 105 | x0.31 |
| x264_crf28 | 16/16 (100%, CI 81-100%) | 16/16 | 301 | x1.00 |
| x264_crf28_x2 | 16/16 (100%, CI 81-100%) | 16/16 | 275 | x0.93 |
| x264_crf28_x4 | 16/16 (100%, CI 81-100%) | 16/16 | 247 | x0.85 |
| chain_av1_x264 | 16/16 (100%, CI 81-100%) | 16/16 | 181 | x0.55 |
| chain_scale_x2 | 12/16 (75%, CI 51-90%) | 8/16 | 78 | x0.25 |

## Per source (closed-set hits over the transforms of H_X1-H_X3)

- chain_scale_x2: missed [('car', 14), ('fruit', 5), ('fruit', 35), ('fruit916', 5)]

## Hypotheses
- **H_X1** x265_crf28 16/16 (>= 14) -> **supported**
- **H_X2** svtav1_crf35 16/16, aom_crf35 16/16 (each >= 12) -> **supported**
- **H_X3** x264_crf28_x2 16/16 (>= 14), chain_av1_x264 16/16 (>= 10), chain_scale_x2 12/16 (>= 10) -> **supported**
- **H_X4** controls: 64 unmarked decodes, accepted 0, extra-decoy null accepts 0/512 -> **supported**
- **H_X5** descriptive: x265_crf34 16/16; svtav1_crf45 16/16; aom_crf45 16/16; x264_crf28_x4 16/16
