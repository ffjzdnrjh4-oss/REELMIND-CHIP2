Null z is NOT unit-variance: rms over all wrong-key rows 3.85; per-file rms 5/50/95th pct = [1.18, 3.62, 6.09] (static hosts add coherently over frames, so z = S/sqrt(Q) is inflated by content). Primary rule: sigma_z = rms of the SAME file's wrong-key z (a stand-in for decoy-key calibration with 1 decoy key, 108 samples). Conservative variant: one global sigma_z.

blind FEC+CRC decoding: 233/252 exact; failures: 19

| N | threshold rule | closed-set recovers (all) | of blind FAILURES | of blind SUCCESSES |
|---|---|---|---|---|
| 10 | per-file null | 252/252 | 19/19 | 233/233 |
| 10 | global null | 242/252 | 11/19 | 231/233 |
| 100 | per-file null | 252/252 | 19/19 | 233/233 |
| 100 | global null | 239/252 | 10/19 | 229/233 |
| 1000 | per-file null | 250/252 | 17/19 | 233/233 |
| 1000 | global null | 237/252 | 8/19 | 229/233 |
| 10000 | per-file null | 249/252 | 16/19 | 233/233 |
| 10000 | global null | 233/252 | 6/19 | 227/233 |
| 100000 | per-file null | 249/252 | 16/19 | 233/233 |
| 100000 | global null | 230/252 | 6/19 | 224/233 |

### Cells where the two rules differ (N=1000, per-file null): blind vs closed-set, by cond and transform

| cond | transform | blind exact | closed-set | n |
|---|---|---|---|---|
| a12_n2 | crf33 | 10 | 12 | 12 |
| a12_n2 | crf36 | 8 | 11 | 12 |
| a6_n10 | crf33 | 10 | 12 | 12 |
| a6_n10 | crf36 | 5 | 11 | 12 |
| a6_n10 | abr_x0.5_400k | 11 | 12 | 12 |
| a8_n10 | crf36 | 9 | 12 | 12 |

### False alarms on the 252 sham wrong-key rows (the candidate list contains the clip's true id; any candidate above threshold = false alarm)

| N | rule | accepted | Wilson 95% |
|---|---|---|---|
| 10 | file | 0/252 | 0.0000-0.0150 |
| 10 | glob | 0/252 | 0.0000-0.0150 |
| 100 | file | 0/252 | 0.0000-0.0150 |
| 100 | glob | 12/252 | 0.0274-0.0814 |
| 1000 | file | 0/252 | 0.0000-0.0150 |
| 1000 | glob | 24/252 | 0.0648-0.1378 |
| 10000 | file | 0/252 | 0.0000-0.0150 |
| 10000 | glob | 20/252 | 0.0520-0.1194 |
| 100000 | file | 0/252 | 0.0000-0.0150 |
| 100000 | glob | 35/252 | 0.1016-0.1870 |
