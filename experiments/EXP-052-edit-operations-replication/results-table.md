# EXP-052 results (auto-generated)

rows 185; decodes 160; rows with errors 0

## Closed-set recovery per edit (5 sources per arm; blind exact in brackets)

| edit | geometric | base | K12_a0.6 |
|---|---|---|---|
| caption |  | 5/5 [5] | 5/5 [5] |
| grade |  | 5/5 [5] | 5/5 [5] |
| blur |  | 5/5 [5] | 5/5 [5] |
| sharpen |  | 5/5 [5] | 5/5 [5] |
| denoise |  | 5/5 [5] | 5/5 [5] |
| grain |  | 5/5 [5] | 5/5 [5] |
| speed125 |  | 5/5 [5] | 5/5 [5] |
| slow05 |  | 5/5 [5] | 5/5 [5] |
| cut_mid |  | 5/5 [5] | 5/5 [5] |
| intro_outro |  | 5/5 [4] | 4/5 [4] |
| mid_insert |  | 5/5 [5] | 4/5 [4] |
| crop_zoom105 | yes | 0/5 [0] | 5/5 [5] |
| kenburns | yes | 3/5 [0] | 4/5 [4] |
| bg_blur_916 | yes | 0/5 [0] | 5/5 [5] |
| double_gen |  | 5/5 [5] | 4/5 [4] |
| pip_75 | yes | 0/5 [0] | 5/5 [5] |

## Hypotheses
- **H_Y1** non-geometric edits, base: 60/60 (100%, CI 94-100%) (>= 90%) -> **supported**
- **H_Y2** pilot arm K12_a0.6 non-geometric: 57/60 (95%, CI 86-98%) vs base 60/60 (100%, CI 94-100%); loss 5 pp (<= 10) -> **supported**
- **H_Y3** geometric edits (crop_zoom105, bg_blur_916, pip_75): pilot 15/15 (100%, CI 80-100%) (>= 60%), base 0/15 (0%, CI 0-20%) (<= 20%) -> **supported**
- **H_Y4** descriptive: kenburns base 3/5, pilot 4/5; pip_75 base 0/5, pilot 5/5
- **H_Y5** controls: 25 unmarked-through decodes, accepted 0, extra-decoy null accepts 0/32 -> **supported**
- **H_Y6** intro_outro + mid_insert, base blind exact: 9/10 (>= 8/10) -> **supported**

Non-geometric cells not recovered: [('K12_a0.6', 'pbc', 'intro_outro'), ('K12_a0.6', 'pbc', 'mid_insert'), ('K12_a0.6', 'fruit', 'double_gen')]
