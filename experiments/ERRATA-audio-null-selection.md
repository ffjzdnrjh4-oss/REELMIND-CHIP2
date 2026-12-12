# ERRATA — audio null scale under lag selection (found in EXP-039)

**Defect.** In `audio_v2.symbol_stats(..., decoy_keys=...)` the decoy-key statistics are evaluated at the lag selected for the TRUE key. The selected true-key z has a larger null scale than decoys that were not selected for: measured on 18 unmarked audio controls the true-key rms is 1.10–1.29 × (mean 1.18 ×) the decoy rms (EXP-039); video has no such effect (1.0 ×).

**Affected claims.**
- EXP-034 closed-set audio decoding (H_A4, null counts "0/280 accepts"): thresholds used fixed-lag decoys, so the audio closed-set false-alarm control was optimistic by ≈ 18 % in sigma. The EXP-034 conclusion (closed-set gives **no** audio gain, H_A4 not supported) is unaffected; the "0/280" null count must not be read as a calibrated false-alarm rate for audio closed-set.
- EXP-039 fusion results (weights and thresholds), see its REPORT.
- Not affected: blind audio decoding (one Viterbi decode + CRC/version check after the lag is fixed): 0 false detections in 63 controls (EXP-036) and in the EXP-034 controls; the CRC test is applied once.

**Fix.** `audio_v2.null_z(y, fs, key, n)`: every decoy key runs its OWN full sync search, so the null is selection-matched (probe: own-search decoy rms 1.04/0.97/0.89 vs true-key unmarked 0.95/1.03/0.88). `cli.detect_joint` uses it. EXP-039b re-runs the fusion experiment with the fix.
