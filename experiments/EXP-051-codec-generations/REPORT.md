# EXP-051 — cross-codec (HEVC, AV1) and multi-generation robustness of the default marker

**Evidence scope:** local lab (H0–H2): our own detector, generic ffmpeg encoders (x264, x265, SVT-AV1, libaom) with arbitrary CRF/preset choices — **not** any platform's encoder settings. Visibility is not part of this experiment. **H3–H5 NOT TESTED.** Pre-registered in `config.json` (committed in `7a48787` before the first clip was embedded). No code was changed for this experiment: it measures the default marker (α 8, no pilots, FEC, CRF-18 export).

## Question
Every earlier robustness test re-encoded with H.264 (plus one never-analysed HEVC entry). Meta has publicly described using AV1 for parts of its delivery and users re-post downloaded files, so codec family and generation count are realistic and were unmeasured. Does the default marker survive HEVC, AV1 and chains of re-encodes as it survives H.264?

## Design
The 16 clips of EXP-042 (14 landscape from 7 CC-BY sources + 2 vertical derivatives, 3 s each), marked once, then transformed by 11 catalogue entries; closed-set decoder (N = 1000, α = 0.001, six per-file decoy keys) plus the blind CRC decoder. Controls: unmarked export of every clip through x265 crf 28, SVT-AV1 crf 35, libaom crf 35 and x264 crf 28 ×2 (64 decodes, true key, closed-set, with 8 extra decoy keys each = 512 additional null draws). 240 result rows, 176 decodes, 0 harness errors. `python3 run.py --workers 1`, `python3 analyze.py`.

## Results
| transform | closed-set | blind exact | median kbps | vs x264 crf28 |
|---|---|---|---|---|
| x265 crf 28 | 16/16 | 16/16 | 220 | ×0.73 |
| x265 crf 34 | 16/16 | 16/16 | 97 | ×0.30 |
| SVT-AV1 crf 35 | 16/16 | 16/16 | 420 | ×1.13 |
| SVT-AV1 crf 45 | 16/16 | 16/16 | 172 | ×0.42 |
| libaom crf 35 | 16/16 | 16/16 | 266 | ×0.75 |
| libaom crf 45 | 16/16 | 16/16 | 105 | ×0.31 |
| x264 crf 28 (reference) | 16/16 | 16/16 | 301 | ×1.00 |
| x264 crf 28 ×2 generations | 16/16 | 16/16 | 275 | ×0.93 |
| x264 crf 28 ×4 generations | 16/16 | 16/16 | 247 | ×0.85 |
| SVT-AV1 crf 40 → x264 crf 30 | 16/16 | 16/16 | 181 | ×0.55 |
| **two ×0.75 downscales (cumulative 0.5625×) with crf 28 then crf 30** | **12/16 (75 %, CI 51–90 %)** | **8/16** | 78 | ×0.25 |

Wilson 95 % CI for 16/16 is 81–100 %. The four closed-set misses of the downscale chain are `car@14`, `fruit@5`, `fruit@35`, `fruit916@5`: all three `fruit` clips fail (960×536 and 576×1024, 60 fps, textured content) plus one `car` clip (768×432, 12.5 fps); the other 12 clips pass. The cause was not diagnosed.

## Hypotheses (pre-registered thresholds)
- H_X1 (x265 crf 28 ≥ 14/16): 16/16 — **supported**.
- H_X2 (SVT-AV1 crf 35 and libaom crf 35 each ≥ 12/16): 16/16 and 16/16 — **supported**.
- H_X3 (x264 ×2 ≥ 14/16; AV1→x264 chain ≥ 10/16; downscale chain ≥ 10/16): 16/16, 16/16, 12/16 — **supported**.
- H_X4 (controls): 64 unmarked decodes with the true key, **0 closed-set acceptances**; 0/512 extra-decoy null acceptances — **supported**.
- H_X5 (descriptive): see the table; at ×0.30–0.42 of the x264 bitrate (x265 crf 34, SVT-AV1 crf 45, libaom crf 45) and after four H.264 generations the marker was still recovered 16/16.

## What this does and does not show
- The default α 8 marker is codec-family agnostic on these clips: no HEVC or AV1 cell and no H.264 chain of up to four generations failed. This is the strongest generic-codec evidence so far, but CRF values of different encoders are not quality-matched, the clips are 3 s of CC-BY sample footage, and the 16 transform cells of one clip share one marked file (cells are not independent). Perfect scores on 16 clips bound the failure rate only to roughly ≤ 17 % (95 %).
- The **only** failure mode found is cumulative downscaling: 0.5625× with two lossy generations gives 12/16 closed-set and only 8/16 blind exact recovery. The failures concentrate on one source family (`fruit`, all three clips) and the cause was not diagnosed (the failing files are not the smallest or lowest-bitrate ones, so the earlier "starved bitrate" explanation is not established here). This is a measured limit, not fixed in this experiment (a follow-up on α for starved/downscaled delivery would be the right next step; no code change was decided here).
- Nothing here says anything about what Instagram does: H3 is untested.

## Decision
No default changes (pre-registered). `docs/MARKER_SPECIFICATION.md` records HEVC/AV1/four-generation H.264 robustness as measured, and the two-step ×0.75 downscale chain as a measured limit.

## Limits
Generic encoder settings; 16 clips × 3 s; one marked file per clip; no pilots, no audio; closed-set results require a registry of candidate ids (blind exact recovery is lower on the downscale chain: 8/16).
