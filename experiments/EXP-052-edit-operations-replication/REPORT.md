# EXP-052 — replication of the Reels-style edit operations (EXP-035) on five independent sources, current pilot configuration

**Evidence scope:** local lab (H0–H2): our own detector, generic ffmpeg filters (**not** any platform's editor), five CC-BY sample sources, one 5-s excerpt each. Visibility was not assessed. **H3–H5 NOT TESTED.** Pre-registered in `config.json` (commit `29f5cca`, before any clip was embedded); reporting only, no default changes. 185 result rows, 160 decodes, 0 harness errors. `python3 run.py --workers 3`, `python3 analyze.py`. The code defaults were final when this ran (`N_LOCAL_MAXIMA = 128`, constellation-search fallback on, float64 spectrum contrast, `--sync-frames` 200).

## Question
EXP-035 measured 16 edit operations on four sources with a superseded pilot configuration (amplitude 1.5, old estimator, 30 sync frames). Do its conclusions hold on five different sources (pbc, store, fruit, faces, bolt) with the current candidate configuration (K = 12, amplitude 0.6, 200 sync frames)?

## Design
Marker α 8 / n_pos 10 / FEC / CRF-18 export; arms **base** (no pilots; plain decoder) and **K12_a0.6** (pilots, `decode_geometric`). 16 edits × 5 sources × 2 arms = 160 decodes; closed-set N = 1000, per-file null from 6 decoy keys. Controls: the unmarked clip pushed through five edits (caption, grade, intro/outro, blurred-background 9:16, PiP) and decoded with the true key by the pilot route plus 8 extra decoy keys (25 files).

## Results (closed-set recovery out of 5 sources; blind exact in brackets)
| edit | geometric | base | K12 a0.6 |
|---|---|---|---|
| caption, grade, blur, sharpen, denoise, grain, speed ×1.25, slow ×0.5, mid cut | no | 5/5 [5] each | 5/5 [5] each |
| 3 s unmarked intro + outro (marked share 5/11) | no | 5/5 [4] | 4/5 [4] |
| 2 s unmarked mid insert | no | 5/5 [5] | 4/5 [4] |
| double transcode (crf 28 → 0.9× + crf 32) | no | 5/5 [5] | 4/5 [4] |
| crop-zoom 1.05 | yes | **0/5** [0] | **5/5** [5] |
| blurred-background 9:16 layout | yes | **0/5** [0] | **5/5** [5] |
| picture-in-picture, marked clip 810 px wide over other content | yes | **0/5** [0] | **5/5** [5] |
| Ken-Burns zoom 1.0 → 1.2 (time-varying) | yes | 3/5 [0] | 4/5 [4] |

## Hypotheses (pre-registered thresholds)
- **H_Y1** non-geometric edits, base arm ≥ 54/60: **60/60** (CI 94–100 %) — supported.
- **H_Y2** the pilot arm loses ≤ 10 points against the base arm on the same 60 cells: 57/60 vs 60/60, loss 5 points — supported. The three lost cells (all in the pilot arm, recovered by the base arm): `pbc` intro/outro, `pbc` mid-insert, `fruit` double transcode. The cause was not diagnosed; plausible explanations (not tested): the pilot sync averages a temporal-mean frame that is diluted by the unmarked share on the 12-fps `pbc` source, and the 0.9× + crf-32 second generation weakens an amplitude-0.6 pilot on `fruit`.
- **H_Y3** geometric edits (crop-zoom, blurred background, PiP): pilot arm 15/15 (≥ 9), base arm 0/15 (≤ 3) — supported.
- **H_Y4** descriptive: Ken-Burns base 3/5 closed-set but 0/5 blind, pilot 4/5; PiP see below.
- **H_Y5** controls: 25 unmarked decodes, **0 acceptances**, extra-decoy null 0/32 — supported.
- **H_Y6** intro/outro and mid-insert, base arm blind exact ≥ 8/10: 9/10 — supported.

## What this does and does not show
- EXP-035's conclusions replicate on new sources: ordinary overlays, grading, filtering, speed changes, cuts, unmarked inserts and a double transcode do **not** need pilots; the three geometric layouts (crop-zoom, blurred-background, PiP) are recovered only with pilots (0/15 → 15/15).
- **PiP caveat (disclosure):** the edit rescales the marked clip to 810 px wide whatever the source width, so the effective scale is ≈ 1.05–1.13× for the 720–768-px sources, 0.84× for `fruit` and 0.79× for `bolt`. It is **not** the 0.63× case of EXP-035 (2/4); PiP below ≈ 0.6× remains an open limit and is not tested here.
- Ken-Burns (continuous zoom) remains unresolved: the pilot arm reached 4/5 here and the base arm 3/5 by closed-set only (blind 0/5), versus the EXP-035 design caveat; five clips and a single zoom speed do not establish robustness, so it stays listed as a limit.
- Five sources, one excerpt each: 5 cells per edit and arm; the lost pilot cells are single clips.

## Limits
Generic ffmpeg edits, not a platform editor; one excerpt per source; low-frame-rate `pbc` (12 fps) interacts with the speed/fps edits; the pilot arm shares clips and keys with the base arm; CC-BY sample footage, local only; no human visibility result.
