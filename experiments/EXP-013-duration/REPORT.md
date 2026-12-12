# EXP-013 — clip duration vs survival at starved bitrates

Local H0–H2 only; H3–H5 NOT TESTED. Pre-registered (`config.json`, committed before the run); one run (746 s). Portrait 1080×1920, alpha 8, floor 0.05, FEC, source segment from 24 s of the user's video (nested clips of 3/6/12 s), 2 contents × 4 trials = 8 files per cell.

## Results: exact recovery (mean BER, mean |z|)
| delivery profile | 3 s | 6 s | 12 s |
|---|---|---|---|
| 720×1280 @ 800k | 8/8 (0.000, z 9.6) | 8/8 (0.000, z 12.5) | 8/8 (0.000, z 20.3) |
| 720×1280 @ 400k | 4/8 (0.104, z 4.4) | 7/8 (0.016, z 5.6) | 8/8 (0.000, z 10.3) |
| 540×960 @ 400k | 3/8 (0.245, z 4.0) | 5/8 (0.089, z 4.7) | 8/8 (0.000, z 7.2) |
| 360×640 @ 400k | 0/8 (0.466, z 3.6) | 0/8 (0.432, z 4.0) | 6/8 (0.065, z 4.7) |

z ratio 12 s / 3 s: 2.1, 2.3, 1.8, 1.3 (the independent-noise expectation is 2.0).
Controls: 0/48 unmarked, 0/96 wrong-key detections.

## Verdicts
- **H_D1 supported:** at 720×1280 @ 400k, recovery goes 4/8 → 8/8 from 3 s to 12 s (≥ 6/8 and +4 files).
- **H_D2 (descriptive):** evidence accumulates roughly like √(frames) at 800k/400k-720 (ratios 2.1–2.3), less at lower resolution (1.8, 1.3): at 360 px wide the lost frequencies reduce the usable signal, the extra frames help less.
- **H_D3 (descriptive):** the 360w@400k boundary that failed 0/8 in EXP-007/010 at 3 s is passed 6/8 at 12 s. So the failure boundary is a function of clip length: the EXP-007/010 boundary statements apply to 3-s clips only.

## Corrections to earlier readings
- EXP-010 measured 720w@400k at alpha 8 as 1/8 for a 3-s clip from the 31 s segment; here a 3-s clip from the 24 s segment gives 4/8 (BER 0.10). Same profile, same alpha: segment-to-segment variation is large (consistent with EXP-002). Cell values from 3-s clips must be read with a wide band.
- Recovery thresholds quoted for "delivery profiles" in HANDOFF/architecture documents should carry the clip length. Real Reels last longer than 3 s, so the 3-s results are conservative for this mechanism, if the platform's encoder behaves like the generic x264 ABR used here (unverified).

## Limits
One source video (nested segments are correlated), generic x264 ABR at fixed bitrates (a platform may use CRF-capped VBR with scene-adaptive allocation), n = 8 per cell, durations up to 12 s, no scene cuts/motion variation controlled, local only. No claim about any platform.
