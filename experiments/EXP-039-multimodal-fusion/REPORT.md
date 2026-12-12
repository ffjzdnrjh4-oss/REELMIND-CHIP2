# EXP-039 — joint audio+video soft-decision decoding (pre-registered hypotheses FAILED; defect diagnosed; repeated as EXP-039b)

Evidence scope: local lab H0–H2, own detectors, generic ffmpeg codecs; **H3–H5 NOT TESTED**; nothing here says a platform reads either channel.
Data: `results.jsonl` (54 video rows, 54 audio rows, 18+18 unmarked controls, 6 end-to-end muxed files), `results-table.md`, `summary.json`. Reproduce: `python3 run.py; python3 analyze.py`.

## Idea
Video and audio carry the same 108-symbol FEC codeword. `fusion.py` combines their per-symbol statistics by maximal-ratio combining, weights `mu_hat/sigma²` with `mu_hat² = max(mean z² − sigma², 0)` and `sigma` the per-file null scale from decoy keys. Expected: +3 dB when both channels are near failure, and a channel without a marker gets weight ≈ 0.

## Result in one table (162 primary cells = 6 clips × 3 α × 3 audio levels × 3 transform pairs; blind exact / closed-set)
| decoder | blind exact | closed-set correct (N = 1000) |
|---|---|---|
| video alone | 90/162 (56 %) | 147/162 (91 %) |
| audio alone | 123/162 (76 %) | 141/162 (87 %) |
| fused | **147/162 (91 %)** | 155/162 (96 %) |

Fusion clearly helps *blind* decoding in the weak regime (e.g. α 3.0 with audio −44 dB: video 1/6, audio 6/6, fused 6/6; α 4.5, −56 dB, mild pair: video 5/6, audio 2/6, fused 6/6). Cross-pairing (video clip i with audio host i+3) gives the same picture (fused 148/162).

## Pre-registered hypotheses: **H_F1–H_F4 are NOT supported**
| id | criterion | measured | verdict |
|---|---|---|---|
| H_F1 | blind exact: rescues ≥ 10 and losses ≤ 2 | rescues 8, losses 3 | **NOT supported** (close, but missed) |
| H_F2 | closed-set rescues ≥ 8 and losses ≤ 2 | rescues 0, losses 3 | **NOT supported**; the target was unreachable by design (either single channel already recovered 158/162, so ≥ 8 rescues was impossible) — a flaw of my pre-registration |
| H_F3 | 0 fused false acceptances in 1296 decoy-pair tests | 1 / 1296 | **NOT supported as written**; note that nominal α = 1e-3 per test predicts 1.3 expected, so "0" was a mis-specified criterion; more importantly the decoy-pair null does not include the lag-selection effect below |
| H_F4 | no harm when one channel carries no marker | audio unmarked: single (video) 30 vs fused 24 blind-exact cells, closed-set 49 vs 43, **2 wrong-id closed-set acceptances** in 54 cells; video unmarked: 41 vs 41, no harm | **VIOLATED** for the unmarked-audio case |
| H_F6 | muxed end-to-end: fused ≥ max(single) | fused 5/6, video 1/6, audio 4/6 | supported (plumbing; 12 s looped video, not a power test) |

## Diagnosis (root cause, measured)
The audio statistic of the TRUE key is evaluated at the lag chosen by a search over many candidate lags (non-coherent sync), i.e. it is *selected* to be large; the decoy keys used to calibrate `sigma` are evaluated at that same lag and are not selected. On the 18 unmarked audio controls the true-key z has rms **1.10–1.29 × (mean 1.18 ×)** the decoy rms (video: 1.0 ×, no selection). Consequences: (i) `sigma_audio` is under-estimated by ≈ 18 %, so (ii) an unmarked audio channel shows an apparent signal `mu_hat > 0` and receives weight, which injects noise into the fused statistic (the loss vs video alone) and (iii) closed-set thresholds that use the under-estimated `sigma` are too low (the 2 wrong-id acceptances). The pairing null in H_F3 used the same biased decoys, so it could not have detected this.
Probe after the fact (`audio_v2.null_z`, every decoy key runs its own sync search): own-search decoy rms 1.04 / 0.97 / 0.89 vs true-key unmarked rms 0.95 / 1.03 / 0.88 on three hosts, i.e. matched.

## Consequence
- Joint decoding as implemented in this run is **not adopted by the registered decision rule**. The qualitative finding (blind exact 56 % / 76 % → 91 %) is real data but is confounded by the calibration defect in exactly the control cases.
- The same bias affects any *audio* closed-set / fusion use of decoys at a fixed lag. Plain blind audio decoding (CRC test after one Viterbi decode) is not affected: 0 false detections in 63 controls (EXP-036); the CRC test is a single decision after the lag is chosen.
- Fix: `audio_v2.null_z` (selection-matched decoys, no free parameter). **EXP-039b repeats the experiment on fresh keys/ids with the fix, a weaker grid with headroom, and corrected null criteria.** Its result, whatever it is, supersedes nothing here: both are reported.

## Limits
6 video clips from 4 sources × 3 s, 6 audio hosts, unrelated pairings; per-stream processing then pairing (justified in config; the end-to-end set checks plumbing only); generic ffmpeg codecs.
