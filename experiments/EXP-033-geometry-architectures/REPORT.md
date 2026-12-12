# EXP-033 — geometry architectures: pilot constellation vs periodic tile layout vs the current marker

Local lab H0–H2 only (own detectors, generic ffmpeg edits); **H3–H5 NOT TESTED; visibility measured only by unvalidated proxies, not by people**. Pre-registered in `config.json` (committed before the run). 6 clips (4 sources, 3 s each) × 4 arms × 13 transforms = 308 decodes + 24 visibility rows + 48 control decodes. Tables: `results-table.md`; raw rows `results.jsonl`; summary `summary.json`.

## What was compared
- **base**: the current marker (α 8, n_pos 10, global random layout), decoded by the best of rescale-to-canvas and the signed alignment search. It has no geometry sync.
- **pilot1.0 / pilot1.5**: the same payload plus 12 key-derived sinusoidal pilots (amplitude 1.0 / 1.5 luma levels, activity-gated), recovered blind from the temporal-mean frame (FFT peaks → constellation matching → DTFT sub-bin refinement → 2×2 matrix incl. rotation, scale, mirror → translation from pilot phases → resampling onto the canonical canvas → ordinary decoder). Closed-set (N = 1000) decoding on top.
- **tile**: payload layout periodic with a 17×13-block tile, geometry from the autocorrelation lattice, no pilots.

## Results
Core set = hflip, rot180, rot90, rot +2°, rot −5°, 0.8× scale + pad, 1.25× zoom, 9:16 crop, synthetic "screen-record" chain (n = 53 cells per arm, crop916 skipped for the 640×272 source):

| arm | exact | closed-set | sync found |
|---|---|---|---|
| base | 0/53 | 0/53 | – |
| pilot1.0 | 50/53 (94 %) | 51/53 (96 %) | 52/53 |
| **pilot1.5** | **52/53 (98 %)** | **53/53 (100 %)** | 53/53 |
| tile | 20/53 (38 %) | 20/53 (38 %) | 48/53 |

Un-transformed ("none") the tile arm decodes only 4/6, base 6/6: **the periodic layout costs baseline robustness**. Harsh/combined cases (descriptive): `scale0.6` pilots 3/6 (pilot frequencies beyond Nyquist after 0.6× downscale), base 5/6 — a plain rescale-to-canvas decode already works when only a pure scale is applied; `rot3_s0.9_crf30` pilot1.5 5/6; `mirror_s0.75_crf33` pilot1.5 5/6 (closed-set same).

## Pre-registered hypotheses
- **H_G1 supported**: pilot1.5 core exact 52/53 (98 %) ≥ 80 %, base 0/53 ≤ 20 %.
- **H_G2 NOT supported**: pilot1.5-only 2 cells, pilot1.0-only 0, one-sided exact McNemar p = 0.25 (n too small; the amplitude effect is not established).
- **H_G3 NOT supported**: tile dihedral 12/18 (67 % < 70 %), other six 8/35 (23 %). The design intent (dihedral-only) is confirmed but weaker than registered; the tile arm is **rejected** (it also lowers un-transformed robustness).
- **H_G4 FALSIFIED — the pilots are expensive**: relative to the base arm pilot1.5 raises the mean Watson D by **+140 %** (limit was +40 %), file size by **+39 %** (limit +15 %); PSNR_Y 41.6 → 36.7 dB. Even pilot1.0 costs +73 % D and +24 % size. By the proxy the pilots roughly double the marker's visibility, so on current evidence they are **not acceptable at these amplitudes** and the cost must be cut before they can be part of an "imperceptible" prototype (→ EXP-037).
- **H_G5 supported**: 48 control decodes (unmarked masters through none / rot +2° / hflip / screen-record, true key), 0 closed-set acceptances, 0/176 extra-decoy null acceptances (Wilson upper 2.1 %). Spurious sync "found" in 4/24 (pilot1.0) and 18/24 (tile) control decodes — a spurious sync produces a wrong resampling but no acceptance, because acceptance needs the calibrated payload statistic.
- **H_G6 (descriptive)**: see the limits above.

## Deviations and problems (disclosed)
1. **One job was lost in the first run**: user@22, arm pilot1.0 (the worker was killed by the kernel after reaching ~12 GB). The cause was found by re-running that job under a 6 GB cap: in `geometry.estimate`, on a control decode of an *unmarked* master, a degenerate matrix B after refinement made the translation search window ~25 000 px wide, so a (15756 × 25676) complex array was requested. Fix (after the run): reject degenerate B (singular values outside [0.4, 2.5]) and cap the window at ±4000 px. This only turns a crash into "no sync"; successful decodes are unaffected, but the code that produced the other 23 jobs predates the fix. The lost job was re-run with the fixed code via `rerun_missing.py` (same job parameters, same RNG draw; `rerun.json`).
2. One recorded failure row is such a crash from the pre-fix code: cockatoo@5, pilot1.0, `mirror_s0.75_crf33` ("Unable to allocate 82.2 GiB"); it is counted as a failure.
3. `run.py` was refactored after the run (`build_jobs()` factored out of `main()`); semantics unchanged.

## Interpretation and decision
Pilot sync solves geometry (rotation, mirror, scale, crop, screen-record chain) at crf 26 on 5 of 6 clips completely and on all 6 with closed-set — **but only at a high visibility and size cost**. The tile idea is dropped. Next: EXP-037 measures the cost–robustness frontier of fewer / weaker / higher-frequency pilots and more averaged frames.

## Limits
6 clips from 4 sources; 3-s clips; ffmpeg rotate/scale/pad/crop are stand-ins for editor operations; the "screen-record" chain is synthetic (no camera, moiré, perspective, glare); one marker strength; crf 26 for most transforms; proxies are not human perception; time-varying geometry (zoom/pan during the clip) is not handled by a single estimate (tested in EXP-035).
