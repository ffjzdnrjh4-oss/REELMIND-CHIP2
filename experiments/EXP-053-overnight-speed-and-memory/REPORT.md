# EXP-053 — overnight speed and memory work on the EXISTING chip (no algorithm change)

**Evidence scope:** engineering only (local, one 4-vCPU container, one synthetic 12 s 720×1280 clip with AAC audio, single run per cell — timings carry ±10 % noise). It says **nothing** about detection probability, robustness, perceptibility or any platform: the point of every change below is that the *output is byte-identical*, so none of those can have moved. H0–H2 unchanged; H3–H5 untested.

Rules followed (user brief, Part V): at most three optimisation tasks; baseline first (pristine worktree at tag `backup/chip-before-workspace` = c246c1d); one main variable per task; result compared against the baseline; no change kept without an equality check; no existing experiment result touched or rerun.

## Baseline (before any change; c246c1d)
Full suite 96 tests: **209 s**. Slowest: `test_joint_audio_video_decode_and_controls` 31.7 s, `test_dihedral_route_recovers…` 20.7 s, `test_closed_set_ids_and_geometry_pilots` 18.2 s.
cProfile of `embed` (12 s clip, no audio): 8.9 s wall, 25 ms/frame in Python; `dct_blocks` 6.8 ms/frame, `idct_blocks` 3.3 ms/frame; ffmpeg encode alone for the same clip 2.9 s.
`embed --pilots` took **173 ms/frame** against 22 ms/frame without pilots → profile: 126 ms/frame inside `geometry.pilot_image`.

## Task 1 — pilot image computed once, not once per frame
*Hypothesis:* `pilot_image(shape,key,amp,K,band)` does not depend on the frame, so its K=12 full-frame float64 cosines are recomputed 360× for nothing.
*Change (one variable):* `functools.lru_cache` around the computation (maxsize 4), array returned read-only.
*Test:* SHA-256 of all embedded luma frames (first 60 frames, pilots 0 and 0.6): **identical** before/after (`frame_hashes_*.json`); whole-file embed outputs byte-identical (`results.json`); unit test compares cached vs uncached values.
*Result:* `embed --pilots 0.45` 63.1 s → 8.4 s (**7.5×**). *Kept.*

## Task 2 — frame-level worker threads in `embed`
*Hypothesis:* frames are independent and numpy releases the GIL, so an ordered thread pool (window = 2×workers frames in flight) cuts the Python part of embedding; x264 competes for the same 4 cores so the gain is bounded (encode alone ≈ 3 s).
*Change:* `cli._ordered_map` (order-preserving, bounded, errors propagate), default `min(4, cpus)` workers, `REELMIND_WORKERS=1` = serial.
*Test:* embedded files byte-identical for 1, 2 and 4 workers (sha256), unit tests for order/exception.
*Result:* embed 8.7 s → 5.9 s (1.5×). Workers 2 vs 4: 5.86 s vs 5.77 s (flat). **Cost:** peak RSS 81 → 188 MB for the 720p clip (frames in flight). *Kept; the memory cost is disclosed.*

## Task 3 — closed-set detection: stop doing the work twice, stop computing what is thrown away
*Findings (profile):* (a) `detect --ids` read and DCT-transformed the file **twice** (once in `decode_closed_set`, once more for the "blind" result that the first detector had already produced); (b) `Detector._stat_from_coefs` computed the block energy `e` (a float64 copy+square of every position) for every detector, but only the `inv_e` weighting uses it.
*Change:* `decode_closed_set` returns its true-key detector's blind result (`out["blind"]`), `cli.detect` uses it; `e` computed only when `weighting == "inv_e"`.
*Test:* complete JSON output of `detect --ids` identical before/after; test asserts the file is read once and that `inv_e` still changes the statistic.
*Result:* `detect --ids` 19.4 s → 9.0 s (**2.2×**). *Kept.*

## Memory defect (not a speed task): whole file held in RAM
`decode_geometric` and `decode_aligned` kept a list of **every** luma frame (≈1 MB per 720p frame, ≈2 MB per 1080×1920 frame; a 30 s 1080p clip ≈ 1.8 GB). Now: `decode_aligned` holds only its `search_frames`; `decode_geometric` counts frames, keeps just the sync frames needed (the sync mean is accumulated on the fly) and streams the rest. Results identical (JSON of `--geometry`, `--geometry --ids`, `--align` equal before/after); a `tracemalloc` test fails on the old code.
Measured: `--align` 443 → 104 MB and 49.2 → 30.0 s; `--geometry` 811 → 475 MB (time unchanged, 24 s).

## Table (6 CLI operations, before → after, single runs)
| operation | before s | after s | speed-up | RSS before MB | RSS after MB |
|---|---|---|---|---|---|
| embed (video only) | 8.8 | 5.91 | 1.49× | 81 | 188 |
| embed `--pilots 0.45` | 63.13 | 8.41 | 7.51× | 80 | 214 |
| detect blind | 4.28 | 3.59 | 1.19× (code path untouched → noise) | 59 | 59 |
| detect `--ids` (closed set) | 19.44 | 9.0 | 2.16× | 77 | 78 |
| detect `--geometry` | 23.94 | 24.41 | 0.98× (time not targeted) | 811 | 475 |
| detect `--align` | 49.22 | 30.0 | 1.64× | 443 | 104 |

## Candidates measured and NOT adopted
- **Vectorised DCT** (one big gemm instead of batched 8×8 matmul): forward 5.3 → 3.2 ms/frame, inverse 2.7 → 2.5 ms/frame, results differ by ~3e-13 (float64 summation order), i.e. not bit-exact by construction; ≈ 2 ms of a 25 ms frame, hidden by the thread pool → not worth leaving the bit-exact guarantee. Rejected on benefit/risk.
- **Block std from DCT energy (Parseval)** to avoid a transposed copy: also not bit-exact; not tried further.
- Time of `detect_geometry` (24 s) is dominated by the pilot search itself (`geometry.estimate`) — not touched; would need its own experiment.

## Hidden degradation check (user brief)
Detection probability, false-positive rate, video quality, audio quality, file size: **unchanged by construction** (output files byte-identical; detector JSON identical). Costs: embed peak RSS up (threads in flight); `decode_geometric` now decodes the file three times instead of once (counting pass, sync pass, detect pass): ≈ +2 s decode time per 12 s clip, saved memory instead.

## Reproduce
`bench.py <repo_root> <label>` (working dir `RM_BENCH_DIR` must hold `key`, `ids.txt`, `pil12.mp4`, `../ws/t12.mp4` as in the original session); `ref_frames.py <repo_root> <out.json>` for the frame hashes; `cmp_*.py` compare the CLI JSON of the pristine worktree and the working tree. Tests: `tests/test_hardening.py` (fail on c246c1d, pass now).
