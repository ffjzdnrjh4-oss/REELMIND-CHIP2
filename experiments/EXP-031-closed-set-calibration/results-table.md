marked true-key decodes: 72; unmarked: 36

- blind FEC+CRC exact: 59/72; closed-set (N=1000, calibrated) hit: 71/72
- among blind successes: closed-set hit 59/59; among blind failures: 12/13

| cond | transform | blind exact | closed hit | n |
|---|---|---|---|---|
| a6_n10 | abr_x0.5_400k | 11 | 12 | 12 |
| a6_n10 | crf33 | 10 | 12 | 12 |
| a6_n10 | crf36 | 5 | 11 | 12 |
| a8_n10 | abr_x0.5_400k | 12 | 12 | 12 |
| a8_n10 | crf33 | 12 | 12 | 12 |
| a8_n10 | crf36 | 9 | 12 | 12 |

## False alarms
- wrong-key null decodes (test decoys on marked and unmarked files): 1/1728 accepted; unmarked files with TRUE key: 0/36 accepted
- pooled null: 1/1764 (Wilson 95% 0.0001-0.0032); nominal family-wise alpha 0.001 -> expected 1.8
- sigma_null marked/unmarked median ratio per clip-transform: 5/50/95th pct [0.98, 1.04, 1.33]
