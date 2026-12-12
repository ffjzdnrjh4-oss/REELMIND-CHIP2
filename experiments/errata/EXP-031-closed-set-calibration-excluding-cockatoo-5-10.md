marked true-key decodes: 60; unmarked: 30

- blind FEC+CRC exact: 53/60; closed-set (N=1000, calibrated) hit: 60/60
- among blind successes: closed-set hit 53/53; among blind failures: 7/7

| cond | transform | blind exact | closed hit | n |
|---|---|---|---|---|
| a6_n10 | abr_x0.5_400k | 9 | 10 | 10 |
| a6_n10 | crf33 | 10 | 10 | 10 |
| a6_n10 | crf36 | 5 | 10 | 10 |
| a8_n10 | abr_x0.5_400k | 10 | 10 | 10 |
| a8_n10 | crf33 | 10 | 10 | 10 |
| a8_n10 | crf36 | 9 | 10 | 10 |

## False alarms
- wrong-key null decodes (test decoys on marked and unmarked files): 1/1440 accepted; unmarked files with TRUE key: 0/30 accepted
- pooled null: 1/1470 (Wilson 95% 0.0001-0.0038); nominal family-wise alpha 0.001 -> expected 1.5
- sigma_null marked/unmarked median ratio per clip-transform: 5/50/95th pct [0.98, 1.02, 1.34]
