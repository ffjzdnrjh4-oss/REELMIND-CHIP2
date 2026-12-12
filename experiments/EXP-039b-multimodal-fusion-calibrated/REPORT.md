# EXP-039b — joint audio+video decoding with a selection-matched audio null (repeat of EXP-039)

Evidence scope: local lab H0–H2, own detectors, generic ffmpeg codecs; **H3–H5 NOT TESTED**; nothing here says a platform reads either channel. Data: `results.jsonl` (54 video rows, 54 audio rows, 18+18 unmarked controls, 6 end-to-end muxed files, 0 errors), `results-table.md`, `summary.json`. Pre-registered in `config.json` (committed before the first run; fresh keys and ids; weaker grid: video α 2.0/3.0/4.5, audio −50/−56/−62 dB). Reproduce: `W=2 python3 run.py; python3 analyze.py`.

## Why this repeat exists
EXP-039 failed its pre-registered hypotheses and exposed a real defect: the audio z of the true key is taken at a *searched* lag, so its null scale is ×1.18 the scale of the fixed-lag decoys used to calibrate σ (`experiments/ERRATA-audio-null-selection.md`). The fix is `audio_v2.null_z` (every decoy key runs its own sync search) and `detect_joint` uses it. EXP-039b re-tests joint decoding with the fixed null, on fresh keys/ids and on a grid weak enough that the single channels are not at ceiling.

## Results (162 primary cells = 6 clips × 3 α × 3 audio levels × 3 codec pairs)
| decoder | blind exact | closed-set correct (N = 1000, calibrated) |
|---|---|---|
| video alone | 45/162 (28 %) | 111/162 (69 %) |
| audio alone | 78/162 (48 %) | 105/162 (65 %) |
| fused (MRC) | **99/162 (61 %)** | **136/162 (84 %)** |
| *either single channel (union)* | 94/162 | 137/162 |

Cross-pairing (video clip i with audio host i+3, shares the video decodes): fused 111/162 blind, 150/162 closed-set; either-single 106 / 151.

The fused column is clearly better than **each** channel alone (+21 blind-exact cells over the better one, +25 closed-set), but almost all of that is the **union** of two complementary channels, not a synergy: fused beats "either single channel decodes" by only **5** blind-exact cells and by **−1** closed-set cell.

Pooled corner table (blind exact, video/audio/fused of 6): e.g. α 4.5, −50 dB, mild: 5/6/6; harsh 2/4/5; abr 3/6/6. Only one (α, level) corner has fused ≥ 90 % while both singles < 90 %: (4.5, −50).

## Pre-registered hypotheses
| id | criterion | measured | verdict |
|---|---|---|---|
| H_F1 | blind exact: rescues ≥ 10 and losses ≤ 2 | rescues **5**, losses 0 | **NOT supported** |
| H_F2 | closed-set: rescues ≥ 5 and losses ≤ 2 | rescues **0**, losses 1 | **NOT supported** |
| H_F3 | fused closed-set acceptances over 1296 decoy-pair tests ≤ 4 AND 0 in 36 true-key unmarked pairs | 2/1296 (Wilson upper 0.56 %); 0/36 | **supported** |
| H_F4 | no harm when one channel carries no marker (fused ≥ single − 1 cell, 0 wrong-id acceptances) | audio unmarked: single 15, fused 15, 0 wrong-id → ok; **video unmarked: single (audio) 26, fused 24 → VIOLATED** (closed-set 35 vs 35, 0 wrong-id) | **NOT supported** |
| H_F5 | descriptive grid | see table above and `results-table.md` | — |
| H_F6 | muxed end-to-end: fused ≥ max(single) | fused 4/6, video 1/6, audio 4/6 | supported (plumbing check, looped 12 s video, not a power test) |

## What the repeat shows
- **The EXP-039 defect is fixed:** with the selection-matched null an unmarked audio channel no longer harms (15 vs 15 blind-exact cells; closed-set 35 vs 37, i.e. −2 cells, the same sign as the video-absent loss, so a small residual cost exists in both no-marker controls) and there are **0 wrong-id closed-set acceptances** in the no-marker controls (EXP-039: 2). The decoy-pair null (2/1296 against 1.3 expected) is consistent with the nominal α.
- **A smaller defect remains:** when the *video* channel carries no marker, fused loses 2 blind-exact cells against audio alone (24 vs 26). The weight estimate `mu_hat² = max(mean z² − σ², 0)` is noisy for an unmarked channel and gives it a small non-zero weight in a few cells. I did not tune this after seeing the data.
- **The pre-registered synergy expectation (+3 dB from combining two weak channels) is not supported** at this grid: only 5 blind-exact cells are decoded jointly that neither channel decodes alone, and none in closed-set (the closed-set decoder already recovers nearly everything either channel can).
- The value of the second channel is **redundancy against different failure modes** (video starved by bitrate vs audio replaced/removed), which is what EXP-026 already showed qualitatively and what the union rows above quantify.

## Post-hoc (not pre-registered; treat as a hypothesis for a future experiment)
A reporting rule "accept if **any** of {video alone, audio alone, fused} validates its own CRC" gives 99/162 blind and 137/162 closed-set on the primary cells (equal to or better than fused in both) and **no harm in either no-marker control** (15/15 and 26/26 blind, 37 and 35 closed-set). The CRC false-accept cost is a factor 3 on a 2⁻²⁰ gate (negligible); the closed-set rule would need a multiple-test correction. `detect --joint` already prints the video, audio and joint decisions separately, so this rule can be applied by the reader without code changes.

## Decision (pre-registered rule: adopt joint decoding as default if H_F1, H_F3 and H_F4 hold)
H_F1 and H_F4 fail → **joint decoding is NOT adopted as the default decoder.** `detect --joint` stays an optional mode, documented with these results: it is at least as good as either channel except in the video-absent control (−2 cells), it never produced a wrong-id acceptance in the controls, and its main benefit is the union of two channels' successes. Single-channel decoding remains the default.

## Limits and disclosed flaws
6 video clips from 4 sources (3 s each), 6 audio hosts of 3 distinct origins, unrelated content pairing (a real Reel keeps both streams in one container; the detection does not use that link). Generic ffmpeg encoders only. EXP-039's mis-specified H_F2/H_F3 criteria were corrected in this pre-registration (stated there). The grid was chosen weaker than EXP-039's to avoid the ceiling; at EXP-039's stronger grid the union is already ≈ 97 % in closed-set, so no method could show a large gain there.
