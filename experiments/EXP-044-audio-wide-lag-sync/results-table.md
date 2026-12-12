# EXP-044 results (auto-generated)

part 1 cells 84, part 2 cells 120, wrong-key controls 28, unmarked controls 28

## Part 1 (untrimmed, 7 hosts x 3 levels x 4 codecs): narrow 68/84 (81%), wide 68/84 (81%)

| level | narrow | wide |
|---|---|---|
| -38 | 24/28 (86%) | 24/28 (86%) |
| -44 | 24/28 (86%) | 24/28 (86%) |
| -50 | 20/28 (71%) | 20/28 (71%) |

narrow-only cells: 0 []; wide-only cells: 0 []

## Part 2 (two copies, first `trim` seconds cut off before the codec): recovery by trim and level

| trim s | level dB | narrow | wide |
|---|---|---|---|
| 0.0 | -32 | 8/8 (100%) | 8/8 (100%) |
| 0.0 | -38 | 8/8 (100%) | 8/8 (100%) |
| 0.0 | -44 | 8/8 (100%) | 8/8 (100%) |
| 1.0 | -32 | 0/8 (0%) | 8/8 (100%) |
| 1.0 | -38 | 0/8 (0%) | 8/8 (100%) |
| 1.0 | -44 | 0/8 (0%) | 8/8 (100%) |
| 2.5 | -32 | 0/8 (0%) | 8/8 (100%) |
| 2.5 | -38 | 0/8 (0%) | 8/8 (100%) |
| 2.5 | -44 | 0/8 (0%) | 8/8 (100%) |
| 5.0 | -32 | 0/8 (0%) | 8/8 (100%) |
| 5.0 | -38 | 0/8 (0%) | 8/8 (100%) |
| 5.0 | -44 | 0/8 (0%) | 8/8 (100%) |
| 8.0 | -32 | 0/8 (0%) | 8/8 (100%) |
| 8.0 | -38 | 0/8 (0%) | 8/8 (100%) |
| 8.0 | -44 | 0/8 (0%) | 8/8 (100%) |

## Hypotheses

- **H_W1** trim >= 2.5 s at -32/-38 dB (48 cells): wide 48/48 (100%) (>= 80%), narrow 0/48 (0%) (<= 25%) -> **supported**
- **H_W2** no harm: wide 68 vs narrow 68 of 84 (wide >= narrow - 2) -> **supported**
- **H_W3** controls: wide false detections 0/56 (narrow 0); true-key/decoy z-rms ratio on unmarked: narrow 0.97, wide 0.98 (0.9-1.1 required) -> **supported**
- **H_W4** median decode time: narrow 7.4 s, wide 7.3 s (ratio 0.98; <= 2) -> **supported**
- wrong-id valid decodes (either variant): 0
