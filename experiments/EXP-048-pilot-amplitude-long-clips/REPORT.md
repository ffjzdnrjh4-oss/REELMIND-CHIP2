# EXP-048 — pilot amplitude on 8-second clips and the number of frames averaged for pilot synchronisation

**Evidence scope:** local lab (H0–H2): our own detector, generic ffmpeg edits, five CC-BY sample sources; visibility only through unvalidated proxies (no human result). **H3–H5 NOT TESTED.** Pre-registered in `config.json` (committed before any clip of this experiment was embedded). Data: `results.jsonl` + `results_b.jsonl` (380 analysed rows, 0 harness errors), tables in `results-table.md`, numbers in `summary.json`, runner `run.py`, analysis `analyze.py`. The clips are built locally in `/tmp/exp048` from the corpus and are not in the repository.

## Question
EXP-043 (3-s clips, old translation estimator) found no pilot arm cheaper than K12 amp 0.6 that reaches 90 % core recovery, and its sync failures sat on the smallest and shortest clips. Does a longer clip (8 s, 240 frames) allow a lower pilot amplitude, and does averaging 200 frames instead of 60 for the pilot sync help?

## Design
Five landscape sources of EXP-042 (pbc, store, fruit, faces, bolt), one new 8-s excerpt each (offsets chosen so that they do not overlap the 3-s excerpts of EXP-042/043/046). Marker α 8 / n_pos 10 / FEC / CRF-18 export, plus K = 12 pilots at amplitude 0.6, 0.45 or 0.3 and a no-pilot base arm (visibility reference). Eight core transforms (hflip, rot180, rot90, rot +2°, rot −5°, scale 0.8 + pad, zoom 1.25, screen-record chain) and two hard combinations (rot 3° + 0.9× + CRF 30; mirror + 0.75× + CRF 33). Every transformed file is decoded twice with the current estimator (`N_LOCAL_MAXIMA = 24`): `sync_frames` 60 and 200 (paired). Closed set N = 1000 with 6 per-file decoy keys; controls = the unmarked export of every clip through none / rot +2° / hflip / screen-record with the true key of each arm and 8 extra decoy keys.

**Disclosure — split run.** The run was started as one process (A: sources in the order pbc, store, fruit, faces, bolt). Because the job order was fixed and the machine had idle CPUs, a second process (B: `--only bolt,faces --out results_b.jsonl`) was started for the last two sources. When A had finished pbc, store and fruit it began `faces` (one duplicate `faces`/base quality row was written); A was then stopped by its process id. `analyze.py` takes the rows of `faces` and `bolt` from `results_b.jsonl` only and ignores the duplicate. Each (source, arm) cell therefore has exactly one set of rows; the two processes used different CPU load, so the recorded decode times are indicative only.

## Results (closed-set hit; Wilson 95 % CI)
| arm | sync | core (8 transforms × 5 clips = 40) | hard (2 × 5 = 10) |
|---|---|---|---|
| K12_a0.6 | 60 | 40/40 (100 %, CI 91–100 %) | 8/10 |
| **K12_a0.6** | **200** | **40/40 (100 %)** | 9/10 |
| K12_a0.45 | 60 | 37/40 (92 %, CI 80–97 %) | 6/10 |
| **K12_a0.45** | **200** | **39/40 (98 %, CI 87–100 %)** | 7/10 |
| K12_a0.3 | 60 | 33/40 (82 %) | 3/10 |
| K12_a0.3 | 200 | 34/40 (85 %) | 4/10 |

Per transform, K12_a0.45 at sync 200: all core transforms 5/5 except scale 0.8 + pad 4/5; hard cases rot3 5/5, mirror + 0.75× + CRF 33 2/5 (K12_a0.6: 4/5). K12_a0.3 fails the screen-record chain on 3 of 5 clips and mirror 0.75× on 4 of 5.

Cost relative to the no-pilot base arm on the same clips (unvalidated proxies): K12_a0.6 Watson D +21 %, size +6 %; **K12_a0.45 D +12 %, size +4 %**; K12_a0.3 D +5 %, size +2 %. Pilot-sync "not found" rate over the 50 decodes per cell: a0.6 0/50 (sync 60) and 1/50 (sync 200); a0.45 4/50 and 3/50; a0.3 9/50 and 9/50. Median decode time 13 s per file (shared CPUs).

## Hypotheses (pre-registered)
- **H_L1 supported.** K12_a0.6 with 200 sync frames: core 40/40 (≥ 36/40).
- **H_L2 supported, at the threshold.** Summed over the three arms (core + hard, 50 cells per arm) sync 200 recovers +6 cells more than sync 60 (a0.6 +1, a0.45 +3, a0.3 +2); the pre-registered threshold was +6, so it is met exactly and the evidence is weak (an improvement of one or two cells would have changed the verdict).
- **H_L3 supported.** K12_a0.45 reaches 39/40 (98 %) with sync 200; K12_a0.3 does not (85 %).
- **H_L5 supported.** 60 unmarked decodes, 0 accepted; extra-decoy null accepts 0/120.
- H_L4 (cost) and H_L6 (hard cases) are descriptive and stated above.

## Decision (by the pre-registered rule)
- Recommended pilot configuration for clips of **8 s or more: K12 amp 0.45 with `--sync-frames 200`**; for 3-s clips K12 amp 0.6 remains the recommendation (EXP-043/046). The CLI `--pilots` default stays 0 (pilots are opt-in); its help text now states both measured settings and the K12 amp 1.0 "robust" option (EXP-046).
- CLI `--sync-frames` default changed 60 → **200** (H_L2). Not measured on 3-s clips: there 200 means "all ≈ 90 frames", which is plausibly harmless but untested.
- The lowest-amplitude arm is not free of cost in robustness: on the two hard combinations a0.6 recovers 9/10 and a0.45 7/10; a user who needs mirror + downscale tolerance should keep a0.6 or a1.0.

## Limits and caveats
- Five sources, one excerpt each: 5 clips per cell; the 90 % threshold means at most 4 misses of 40, and the Wilson interval of 39/40 is 87–100 %. A reader should not take "a0.45 ≥ 90 %" as a precise estimate.
- The excerpts differ from EXP-043's, so the improvement from 3 s to 8 s may be partly content (the sources were not matched).
- Generic ffmpeg edits, not any platform's pipeline. 8 s is shorter than a typical Reel.
- The visibility figures are proxies; no human test has been run. H3–H5 NOT TESTED.
- Open: the pilot translation estimator still ranks candidates by refined coherence from the best 24 raw grid maxima; EXP-049 examines why that fails on one 1080p screen-record file.
