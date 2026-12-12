# EXP-042 — replication of the operating points on seven new sources and two vertical derivatives

**Evidence scope: local lab, H0–H2 only** (own detectors, generic ffmpeg transforms, not Instagram's pipeline). **H3–H5 NOT TESTED.** Visibility is reported only through unvalidated proxies (PSNR_Y, SSIM_Y, Watson-style D); nothing here says a person cannot see the marker.
Pre-registered in `config.json` before the first marker was embedded in these sources (sources chosen from names/thumbnails/probe metadata only; all 7 downloaded files are used, none dropped). Raw rows: `results_car.jsonl` (smoke run), `results_rest.jsonl`, `results_resume1.jsonl`; analysis: `python3 analyze.py` → `results-table.md`, `summary.json`.

## Question
Do the operating points fixed on four sources (EXP-029/033, one of them the owner's video) hold on seven different sources (432p–1080p, 12–60 fps, one full-range `yuvj420p` source) and two vertical (9:16) derivatives? The plain arms are a8/a6 (α 8 / α 6, 10 positions, FEC, closed-set N = 1000); the geometry arm is `pilot1.5` (α 8 + 12 pilots at amplitude 1.5, EXP-033 configuration) on the 9-transform core set.

## Design
7 landscape sources × 2 start offsets × 3-s clips (= 14 clips) + 2 vertical derivatives × 1 start (= 2 clips) → 16 clips; arms a8, a6 on 7 transforms (crf28, crf33, crf36, scale 0.75 + crf28, 24 fps + crf28, ABR 800k at ×0.667, ABR 400k at ×0.5), `pilot1.5` and its `base` reference on 9 geometric transforms (hflip, rot180, rot90, rot +2°, rot −5°, 0.8× + pad, 1.25× zoom, 9:16 crop for wide sources, synthetic screen-record chain); controls for every clip; visibility proxies for every arm.
Rows: 632 (no harness error rows, no duplicate cells).

## Results (closed-set hit = accepted and correct id; blind exact in brackets)
- **H_N1 supported.** a8, mild transforms: closed-set 42/42, blind exact 42/42 (Wilson 95 % 92–100 %); every source 6/6.
- **H_N2 supported.** a8, harsh transforms (crf36, ABR 400k at ×0.5): closed-set 28/28, blind exact 26/28 (93 %); both blind failures are `fruit` @crf36 and are recovered by the closed-set decoder.
- **H_N3 (a6 vs a8): a6 acceptable — with a caveat that the comparison is at the ceiling.** Closed-set: a8 98/98, a6 98/98 on all landscape cells; discordant pairs 0/0 (McNemar p = 1.0 is uninformative, not evidence of equivalence). **Blind exact differs**: a8 harsh 26/28, a6 harsh 22/28 — all six a6 blind failures are `crf36` cells (car ×2, fruit ×2, faces ×2); the two `fruit` cells also fail at a8, so four cells are a6-only blind losses (car ×2, faces ×2). a6 mild 42/42 (blind and closed-set). Consequence: a6 is a valid lower-visibility operating point **only with closed-set decoding**; for blind decoding of harsh deliveries α 8 stays safer.
- Vertical derivatives (n = 1 clip each, same footage as their landscape parents): a8 closed-set 14/14 (blind 13/14), a6 closed-set 13/14 (blind 11/14; the miss is `fruit916` @crf36).
- **H_N4 supported.** Geometry core set, `pilot1.5`: **130/132 closed-set (98 %, Wilson 95 % 95–100 %)**; `base` (no pilots) **0/132**. Per transform: hflip, rot180, rot90, rot +2°, rot −5°, 0.8×+pad, 1.25× zoom each 16/16, crop916 4/4, **screen-record 14/16**.
  - The two failures are both `classroom` (1920×1080) under the screen-record chain (scale to 1000 px width ⇒ 0.52× downscale, pad to 1080×1920, CRF 23, 60 fps) with **sync found** and **no decoded id**. The marker payload, not the pilots, is the likely limit (the 8×8-block positions of a 1080p frame are destroyed by a 0.52× downscale); this is a hypothesis, **not tested in this experiment**; a separate probe of the scale boundary is planned (result, if run, is recorded under `experiments/explorations/`).
- **H_N5 supported.** Controls: 96 unmarked-clip decodes (true key) and 112 wrong-key closed-set decodes on marked cells: 0 acceptances; 0 wrong-id acceptances of marked cells; total 0 of 328 tests (Wilson 95 % upper bound 1.16 %).
- **H_N6 supported.** The full-range source `classroom`: a8 mild 6/6 (closed-set and blind). The lab read path converts to limited-range `yuv420p`, so this does not test a decoder that reads the full-range plane directly (that was the clean-room implementer's question; spec revision 2 states the convention).
- **H_N7 supported (descriptive).** Per-source mean Watson D at a8 ranges 2.20 (`pbc`) to 9.91 (`bolt`) (max/min 4.50; EXP-032 clean-source value 1.9): **a fixed α is not a fixed visual cost.** `store` (D 7.2, PSNR_Y 33.0 dB) and `bolt` (D 9.9, PSNR_Y 32.1 dB, size ×1.86) are the costly sources — low-resolution or dark/flat material; α 8 on such sources would very likely be visible, which the proxies cannot confirm.

## Cost of the geometry arm (proxies, mean over sources)
pilot1.5 vs a8: Watson D **+111 %** (e.g. `classroom` 3.8 → 10.3, `bolt` 9.9 → 16.9), file size ×1.69 vs ×1.40 (CRF-18 export, 3-s clips). This replicates the EXP-033 finding (+140 %, +39 %) that pilot1.5 is expensive; the cheaper K12 α 0.6 configuration is the subject of EXP-037/043.

## What this does and does not show
- The a8/a6 operating points and the closed-set decoder replicate on seven new sources with 0 failures in closed-set mode for 98 landscape cells and 0 false acceptances in 328 control tests. The pilot arm recovers 98 % of the 9-transform core set where the plain marker recovers 0 %.
- It does **not** show imperceptibility (proxy only; `store`/`bolt` proxies are high), robustness against Instagram's encoder, long-clip behaviour, or anything about the platform. Sources are CC-BY **sample surveillance/demo footage**, not Reels-style creator content; clips are 3 s; the two vertical derivatives are not independent footage; each source contributes only two clips (per-source rates have wide intervals); most cells are at the ceiling, so the experiment cannot rank a8 and a6 in closed-set mode.

## Disclosures (process)
1. **Worker restart.** The "rest" run (`results_rest.jsonl`) was killed by a session worker restart after 26 of 42 jobs. The 16 missing jobs (faces@5 a8; faces@40 ×3 arms; bolt ×6; classroom916 ×3; fruit916 ×3) were re-launched with the `--skip-done` option added to `run.py` (`completed_jobs`) and written to `results_resume1.jsonl`. No cell was run twice (verified: 0 duplicate keys across the three files); no result was discarded or selected.
2. The first run was a one-source smoke run (`results_car.jsonl`) with the same code and configuration; it is included in the analysis.
3. The `analyze.py` count for the control hypothesis (H_N5) was corrected before this report so that the test count sums 2 per a8 control row and 1 + null tests per pilot control row.
4. Licence: the repository LICENSE is CC BY 4.0; per-video rights were not independently verified, so the media stay local, are not committed, and are listed only in `experiments/corpus/MANIFEST.json`.
