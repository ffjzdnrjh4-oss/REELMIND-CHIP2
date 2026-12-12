# EXP-029b — clean re-run of cockatoo@5 and @10 pooled with the unaffected EXP-029 rows (auto-generated)


### mild transforms ['crf28', 'scale75_crf28', 'fps24_crf28']: exact recovery (CRC ok, 48/48 bits)

| set | a8_n10 | a12_n2 | a6_n10 |
|---|---|---|---|
| original rows without cockatoo@5/@10 | 30/30 (0.89-1.00) | 30/30 (0.89-1.00) | 30/30 (0.89-1.00) |
| clean cockatoo@5/@10 | 6/6 (0.61-1.00) | 6/6 (0.61-1.00) | 6/6 (0.61-1.00) |
| POOLED | 36/36 (0.90-1.00) | 36/36 (0.90-1.00) | 36/36 (0.90-1.00) |

### harsh transforms ['crf36', 'abr_x0.5_400k']: exact recovery (CRC ok, 48/48 bits)

| set | a8_n10 | a12_n2 | a6_n10 |
|---|---|---|---|
| original rows without cockatoo@5/@10 | 19/20 (0.76-0.99) | 18/20 (0.70-0.97) | 14/20 (0.48-0.85) |
| clean cockatoo@5/@10 | 4/4 (0.51-1.00) | 4/4 (0.51-1.00) | 4/4 (0.51-1.00) |
| POOLED | 23/24 (0.80-0.99) | 22/24 (0.74-0.98) | 18/24 (0.55-0.88) |

### all transforms ['crf28', 'crf33', 'crf36', 'scale75_crf28', 'fps24_crf28', 'abr_x0.667_800k', 'abr_x0.5_400k']: exact recovery (CRC ok, 48/48 bits)

| set | a8_n10 | a12_n2 | a6_n10 |
|---|---|---|---|
| original rows without cockatoo@5/@10 | 69/70 (0.92-1.00) | 67/70 (0.88-0.99) | 64/70 (0.83-0.96) |
| clean cockatoo@5/@10 | 14/14 (0.78-1.00) | 14/14 (0.78-1.00) | 14/14 (0.78-1.00) |
| POOLED | 83/84 (0.94-1.00) | 81/84 (0.90-0.99) | 78/84 (0.85-0.97) |

## Paired comparisons over (clip x transform) cells, pooled (exact McNemar)

- a12_n2 vs a8_n10: a12_n2-only 0, a8_n10-only 2, p = 0.5
- a6_n10 vs a8_n10: a6_n10-only 0, a8_n10-only 5, p = 0.0625

## Quality of the clean cockatoo excerpts (marked master vs unmarked master)

| clip | cond | PSNR_Y | SSIM_Y | size ratio |
|---|---|---|---|---|
| cockatoo@5 | a8_n10 | 40.6 | 0.9675 | 2.68 |
| cockatoo@5 | a12_n2 | 43.2 | 0.9813 | 2.00 |
| cockatoo@5 | a6_n10 | 42.6 | 0.9787 | 2.16 |
| cockatoo@10 | a8_n10 | 41.6 | 0.9736 | 2.47 |
| cockatoo@10 | a12_n2 | 43.9 | 0.9832 | 1.88 |
| cockatoo@10 | a6_n10 | 43.4 | 0.9816 | 2.02 |

## Controls in the clean rows

- sham_wrong_key: 0/42 detections (Wilson upper bound 0.0838)
- control_unmarked: 0/28 detections (Wilson upper bound 0.1206)
