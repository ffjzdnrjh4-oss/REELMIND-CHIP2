Null z is NOT unit-variance: rms over all wrong-key rows 4.06; per-file rms 5/50/95th pct = [1.16, 4.01, 6.24] (static hosts add coherently over frames, so z = S/sqrt(Q) is inflated by content). Primary rule: sigma_z = rms of the SAME file's wrong-key z (a stand-in for decoy-key calibration with 1 decoy key, 108 samples). Conservative variant: one global sigma_z.

blind FEC+CRC decoding: 200/210 exact; failures: 10

| N | threshold rule | closed-set recovers (all) | of blind FAILURES | of blind SUCCESSES |
|---|---|---|---|---|
| 10 | per-file null | 210/210 | 10/10 | 200/200 |
| 10 | global null | 203/210 | 7/10 | 196/200 |
| 100 | per-file null | 210/210 | 10/10 | 200/200 |
| 100 | global null | 202/210 | 6/10 | 196/200 |
| 1000 | per-file null | 210/210 | 10/10 | 200/200 |
| 1000 | global null | 202/210 | 6/10 | 196/200 |
| 10000 | per-file null | 210/210 | 10/10 | 200/200 |
| 10000 | global null | 199/210 | 6/10 | 193/200 |
| 100000 | per-file null | 210/210 | 10/10 | 200/200 |
| 100000 | global null | 198/210 | 5/10 | 193/200 |

### Cells where the two rules differ (N=1000, per-file null): blind vs closed-set, by cond and transform

| cond | transform | blind exact | closed-set | n |
|---|---|---|---|---|
| a12_n2 | crf33 | 9 | 10 | 10 |
| a12_n2 | crf36 | 8 | 10 | 10 |
| a6_n10 | crf36 | 5 | 10 | 10 |
| a6_n10 | abr_x0.5_400k | 9 | 10 | 10 |
| a8_n10 | crf36 | 9 | 10 | 10 |

### False alarms on the 252 sham wrong-key rows (the candidate list contains the clip's true id; any candidate above threshold = false alarm)

| N | rule | accepted | Wilson 95% |
|---|---|---|---|
| 10 | file | 0/210 | 0.0000-0.0180 |
| 10 | glob | 0/210 | 0.0000-0.0180 |
| 100 | file | 0/210 | 0.0000-0.0180 |
| 100 | glob | 5/210 | 0.0102-0.0545 |
| 1000 | file | 0/210 | 0.0000-0.0180 |
| 1000 | glob | 21/210 | 0.0663-0.1480 |
| 10000 | file | 0/210 | 0.0000-0.0180 |
| 10000 | glob | 15/210 | 0.0438-0.1145 |
| 100000 | file | 0/210 | 0.0000-0.0180 |
| 100000 | glob | 23/210 | 0.0741-0.1590 |
