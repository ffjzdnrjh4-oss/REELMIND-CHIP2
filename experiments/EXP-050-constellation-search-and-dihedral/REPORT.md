# EXP-050 — constellation-search fallback, translation-refinement budget, pilot-free dihedral route

**Evidence scope:** local lab (H0–H2): our own detectors, generic ffmpeg transforms, 16 CC-BY sample clips (3 s). Visibility is judged only by unvalidated proxies (Watson-style D, file size); no human result exists. **H3–H5 NOT TESTED.** Pre-registered in `config.json` (commit `cbb03b1`, before any clip of this experiment was embedded). Code under test: commit `a861ff7` (`geometry.hough_constellation`, `pipeline.decode_dihedral`, `detect --dihedral`). 1341 result rows, 984 pilot-arm decodes, 181 dihedral decodes, **0 harness errors**. `python3 run.py --workers 3`, `python3 analyze.py`.

## Disclosures that limit what the numbers mean
1. **Not held out.** The fallback and the dihedral route were written after a diagnostic on the 24 "no sync" failures of EXP-046 (same 16 clips). The claim is limited to "recovers more on these clips, does no harm, no false acceptance".
2. The two pilot arms share clips, transforms and keys, so pooled McNemar p-values are optimistic.
3. H_U2 is met **exactly at its threshold** (+5 cells, pre-registered ≥ +5); the exact McNemar p-value is 0.0625, not below 0.05.
4. EXP-049 (N_LOCAL_MAXIMA 24 vs 128) was stopped early and its question is folded in here.
5. **A numerical defect was found while analysing this run** (see "Post-hoc finding" below); it was fixed after the pre-registered run, and a sensitivity re-run is reported separately. The pre-registered numbers in the tables are from the unfixed code.

## Results (closed-set recovery; pilot arms K = 12, 3-s clips)
Paired over 11 transforms (164 cells per arm): c24 = `N_LOCAL_MAXIMA` 24, no fallback (state after EXP-046); c128 = 128; c128h = 128 + constellation-search fallback.

| arm | n | c24 | c128 | c128h |
|---|---|---|---|---|
| K12 a0.6 | 164 | 147 | 148 | 152 |
| K12 a1.0 | 164 | 157 | 158 | 159 |
| pooled | 328 | 304 | 306 | **311** |

No cell recovered by c24 was lost by c128h. c128 vs c24: 2 gained / 0 lost (p = 0.5). c128h vs c128: 5 gained / 0 lost (p = 0.0625).

Core set (9 transforms; crop916 only for ≥ 1000-px frames) and hard set (rot 3° + 0.9× + CRF 30; mirror + 0.75× + CRF 33), K12 a0.6 / a1.0:

| | core c24 | core c128h | hard c24 | hard c128h | hard, final route (c128h, else dihedral) |
|---|---|---|---|---|---|
| K12 a0.6 | 124/132 (94 %) | **129/132 (98 %)** | 23/32 | 23/32 | 28/32 |
| K12 a1.0 | 130/132 (98 %) | **132/132 (100 %)** | 27/32 | 27/32 | 32/32 |

Cost over the no-pilot base arm (unvalidated proxies): K12 a0.6 Watson D +24 %, size +5 %; K12 a1.0 D +60 %, size +13 %.

Where each estimator step helped (pooled, per transform out of 32 cells): scale 0.8 + pad 27 → 31, screen-record chain 28 → 31 (c24 → c128h); rot 3° + 0.9× + CRF 30 stays 29/32 (a0.6: 13/16); the two 1080p classroom@4 screen-record cells (one per pilot arm) that c24 missed are recovered (H_U7).

### Pilot-free dihedral route (base arm: α 8 marker, **no pilots in the file**)
| transform | closed-set |
|---|---|
| hflip | 16/16 |
| rot180 | 16/16 |
| rot90 | 16/16 |
| mirror + 0.75× + CRF 33 | 15/16 (all via the hflip operation) |
| rot ±2–5°, 0.8× + pad, 1.25× zoom, 9:16 crop, screen record, rot 3° + 0.9× | 0/16 (0/4 crop916): non-dihedral geometry, as expected |

On the pilot arms the route recovered 10 of the 11 `mirror + 0.75× + CRF 33` cells that c128h missed (the pilots are destroyed in those files; the payload is not). Pooled final-route recovery of that transform: 15/16 (a0.6) and 16/16 (a1.0).

## Hypotheses (pre-registered thresholds)
- **H_U1** (no harm of N = 128): c128 306 vs c24 304; per arm 148 vs 147, 158 vs 157 — **supported**.
- **H_U2** (fallback ≥ +5 over c128): 311 vs 306 = +5, 0 cells lost — **supported (at threshold; p = 0.0625)**.
- **H_U3** (dihedral recovers ≥ 8 of the mirror cells c128h misses): 10 of 11 — **supported**.
- **H_U4** (pilot-free flips ≥ 90 %, falsified < 75 %): 63/64 (98 %, CI 92–100 %) over hflip, rot180, rot90, mirror + 0.75× + CRF 33 — **supported**.
- **H_U5** (controls): 128 unmarked decodes (64 pilot route, 64 dihedral route), **0 closed-set acceptances**, extra-decoy null acceptances 0/2160 (Wilson upper bound 0.17 %). The pilot route reported `sync` on **14 of 64 unmarked files** (the route that produced the sync is not recorded per control; the payload test rejected all of them): a false *sync* is common on unmarked content and is only harmless because acceptance is decided by the payload statistic — **supported**, but see the post-hoc finding.
- **H_U6** (cost): median estimate + decode wall time c24 9.2 s, c128 9.2 s, c128h 9.0 s, c128h/c24 = 0.97 (shared-CPU wall time, indicative only; dihedral route median 5.8 s) — **supported**.
- **H_U7** (classroom@4 screen-record): c24 0/2, c128 2/2, c128h 2/2 — **supported** (the diagnostic from `experiments/explorations/classroom4_screen_record/`).

## Decision by the pre-registered rule
`geometry.N_LOCAL_MAXIMA = 128`; constellation-search fallback stays enabled (`HOUGH_ENABLED = True`); the dihedral route stays **opt-in** (`detect --dihedral`) and the specification documents it as the recommended answer to mirror / 90°-rotation **without** the pilot cost. Constants and defaults are set in the code commit that follows this report.

## Post-hoc finding: float32 accumulation made the box-mean spectrum contrast negative on some frames
The run printed `RuntimeWarning: invalid value encountered in log1p` from the constellation search in 6 of 48 jobs. Diagnosis (probe on all 64 unmarked control files): 13 of them (mostly the 60-fps `fruit` clips and several 1080p screen-record files) had a **negative local-mean power** in up to 0.9 % of the spectrum bins (S down to −64) because `_spectrum_snr` accumulated a float32 running sum whose low-frequency terms dwarf the small high-frequency bins; none of the 13 pilot cells that c128h failed on showed it. Consequences for the numbers above: on such frames the search map contains NaN at those bins, `np.argmax` returns the first NaN, and `_search_similarity` then skips that mirror sign altogether, so the fallback is effectively disabled on those frames; the pre-registered fallback numbers are therefore a **lower bound** for such frames. A NaN score cannot produce an acceptance, so the control result is not weakened. `find_peaks` shares the same map, so spurious large local SNR is conceivable there too; the 14/64 false syncs may partly come from it.
Fix (after the pre-registered run): the cumulative sums are computed in float64 and the box mean is clipped at 0 (`geometry._spectrum_snr`). The 17 pilot cells that c128h missed and the 64 control files were re-checked with the fixed code on three sources (see "Sensitivity re-run").

## Sensitivity re-run after the numerical fix
Re-run of the same harness (`run.py --only car,pbc,fruit --out <file>`, 6 clips × 3 arms, 18 jobs) with the fixed code; comparison by `compare_fix.py <results file>` (the re-run file is not committed; its numbers are printed below). **0 `RuntimeWarning`s** (6 of 48 jobs had them before).

| quantity (6 clips) | pre-registered run | after fix |
|---|---|---|
| pilot-arm cells, c24 / c128 / c128h closed-set hits (120 cells each) | 101 / 101 / 105 | 101 / 101 / 105; **0 cells gained, 0 lost, 0 route changes** |
| dihedral decodes (75 cells), closed-set hits | 33 | 33 |
| unmarked controls, pilot route (24 files): acceptances / `sync` reported / null accepts | 0 / 7 / 0 | 0 / 5 / 0 |
| unmarked controls, dihedral route (24 files): acceptances / null accepts | 0 / 0 | 0 / 0 |

So the defect changed **no recovery result** on these sources (the negative-contrast frames were the unmarked controls, not the cells on which the fallback decided), and it removed 2 of 7 false syncs on the unmarked controls (7 → 5 of 24 files). The decision above stands. The fix touches `geometry._spectrum_snr`, which `find_peaks` also uses; the identical results on 120 paired cells are the regression check, not a proof for every frame size (sources car, pbc, fruit only; the 1080p classroom clips and the vertical derivatives were not re-run).

## Limits
Same 16 clips as EXP-042/043/046, not held out; 3-s clips; generic ffmpeg transforms, not any platform's pipeline; the dihedral route multiplies the false-acceptance opportunities by the number of operations tested (closed-set α is Bonferroni-corrected, the blind CRC decision per operation is not); wall times are shared-CPU; the pilots' visibility cost is an unvalidated proxy; no human test.
