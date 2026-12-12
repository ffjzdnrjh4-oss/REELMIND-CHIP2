# EXP-030 / EXP-031 — closed-set (codebook) detection with per-file null calibration

Local lab results (H0-H2 only). Concerns the DECISION RULE applied to the detector's per-symbol statistics; says nothing about any platform.

## EXP-030 (offline re-analysis of EXP-029's 252 stored z vectors; `analyze.py`, `results-table.md`)
- Blind FEC+CRC: 233/252 exact (19 failures, concentrated at crf36 and starved delivery).
- Closed-set identification, N = 1000 candidates, family-wise alpha 0.001, **per-file null scale**: 250/252; it recovered **17/19** of the blind failures and 233/233 of the blind successes. N = 10..1e5: 252/252 down to 249/252 (monotone, H_CS4 supported).
- **Finding that changes the detector's interpretation:** z = S/sqrt(Q) is NOT unit-variance. The rms of z under a wrong key is 1.2-6.1 across files (median 3.6), because a static host adds coherently over frames. With ONE global null scale the false-alarm rate was 24/252 at N = 1000 (H_CS3 falsified for that rule); with the null scale measured on the same file it was 0/252. mean|z| is therefore content-dependent and must not be used as an absolute confidence.
- The primary rule (per-file null) was a refinement chosen after I saw the global-null failure; the pre-registration says only "null z-variance estimated from the wrong-key rows". Disclosed.

## EXP-031 (end to end on real decodes; `run.py`, `analyze.py`, `results-table.md`)
`pipeline.decode_closed_set`: one pass computes the true-key z and 8 decoy-key z (null scale of that file) plus 16 further decoy keys used only to measure false alarms.
- 72 marked true-key decodes (a8_n10 and a6_n10; crf33, crf36, abr_x0.5_400k): blind 59/72 exact, closed-set (N = 1000, alpha 0.001) **71/72**; among the 13 blind failures it recovered 12.
- **False alarms: 1/1764** null decodes accepted (wrong-key decodes of marked files, decoy keys on unmarked files; Wilson 95 % 0.0001-0.0032, nominal expectation 1.8). Unmarked files with the true key: 0/36.
- Null scale of marked vs unmarked versions of the same clip: median ratio 1.04 (95th pct 1.33): calibration is not inflated by the marker.
- Hypotheses: H_CS5 supported (1 <= 5); H_CS6 supported (59/59, 12/13); H_CS7 supported; H_CS8 supported.

## Interpretation and limits
- Sensitivity gain is real but conditional: it needs the creator's id list at detection time. It does not answer "is any marker present?" (open-set), where the blind decoder or a presence test is still needed. The gain at N = 1000 is about 2.4 sigma of correlation (7.2 -> 4.8 sigma threshold) plus the removal of the CRC overhead; it cannot rescue files whose marker is gone (crf38 and below were not retested here).
- 1/1764 does not prove the 0.001 level; it is consistent with it. The Gaussian-null model was checked only on this corpus.
- Same z as before: no new media was marked in EXP-030; EXP-031 re-decodes existing EXP-029 masters.
- The literature agent found no direct measurement of codebook vs blind decoding in the watermark literature (research/LITERATURE_SCAN_2026-12.md Q3); this is a first local measurement.
