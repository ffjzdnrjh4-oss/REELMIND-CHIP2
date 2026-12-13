# OVERNIGHT ENGINEERING REPORT — hardening of the existing chip + REELMIND PROFILE COMPILER

Date: 2026-12-13 · Branch: `claude/reelmind-engineering-hardening-1797137622` (local, **not pushed**, **not merged**, `main` untouched) · Evidence scope: **local laboratory, H0–H2**. Nothing here shows that Instagram/Meta reads, ingests or ranks on the marker (H3–H5 untested). Local decoding ≠ platform recognition. No video was published, no account used.

## 1. What was there before (protected)
- Chip at commit **c246c1d** (27 modules, payload v1 = 48 bit, 96 tests passing in **209 s**), plus the workspace commit be4754f.
- Protection: tag `backup/before-overnight-hardening` (be4754f), tag `backup/chip-before-workspace` (c246c1d), a pristine worktree of c246c1d used for every "before" number, work on a **separate branch**. No experiment result (EXP-001…052) was edited or rerun; no payload/architecture change; every change is a normal commit and can be undone with `git revert` / by checking out a tag.

## 2. Confirmed defects fixed (each has a test that FAILS on c246c1d and passes now — `tests/test_hardening.py`)
| # | defect (reproduced on the unmodified code) | fix |
|---|---|---|
| 1 | **Phone videos with rotation metadata were scrambled but reported as success.** `probe` returned the stored size while ffmpeg autorotates the decoded frames; `read_frames` reshaped the buffer to the wrong shape → output PSNR ≈ **16 dB** vs source, embed/detect still "succeeded". | `video_io.probe` reports the DISPLAY size (+ `rotation`, `stored_*`, `r_fps`, `vfr`, audio duration); same clip now PSNR 39.3 dB (320×192 rotated test), exact decode. |
| 2 | Missing file / non-video / audio-only input → raw tracebacks (`CalledProcessError`, `StopIteration`). | `VideoError`; CLI prints one line, exit code 2. |
| 3 | `detect --ids 1,2,3` (a comma list instead of a file) → traceback. | clear one-line error. |
| 4 | **Memory:** `decode_geometric` / `decode_aligned` held every luma frame of the file in a list (≈ 2 MB per 1080×1920 frame; 30 s ≈ 1.8 GB). | streamed; results identical; `--align` 443 → 104 MB, `--geometry` 811 → 475 MB (12 s 720p). |
| 5 | `detect --ids` decoded the file twice (second pass reproduced what the first detector had computed). | one pass, identical JSON. |
| 6 | Detector computed block energy for every detector though only `inv_e` weighting uses it. | computed only when needed (bit-identical results). |
| 7 | `embed --pilots` recomputed the frame-independent pilot image (12 full-frame cosines) for every frame. | cached; embedded files byte-identical. |

Examined and **not** a defect: variable-frame-rate sources keep frame count, duration and audio sync (kept as a regression test); `--audio-db auto` refusing audio < 10.4 s is intended behaviour (the compiler now decides the audio mode itself).

## 3. Measured speed-ups (EXP-053; one 12 s 720×1280 clip with AAC audio, 4 vCPU, single runs ±10 %)
| operation | before | after | note |
|---|---|---|---|
| embed (video) | 8.8 s | 5.9 s (1.5×) | frame worker threads; RSS 81 → 188 MB (cost disclosed) |
| embed `--pilots 0.45` | **63.1 s** | **8.4 s (7.5×)** | pilot image cache; output byte-identical |
| detect `--ids` | 19.4 s | 9.0 s (2.2×) | one pass |
| detect `--align` | 49.2 s | 30.0 s (1.6×), RSS 443 → 104 MB | streaming |
| detect `--geometry` | 23.9 s / 811 MB | 24.4 s / 475 MB | memory only; now reads the file three times (counting, sync, decode) |
| detect blind | 4.3 s | 3.6 s | code path untouched → noise |
Output files of embed (plain and pilots) are **byte-identical** to the old ones (sha256), detector JSON identical → detection probability, false positives, video/audio quality and size cannot have changed. The full test suite takes about the same time as before (214 s vs 209 s for 96 tests; it now holds 137), because its time is dominated by audio and small-clip tests. Rejected after measuring: vectorised DCT (≈ 2 ms of 25 ms per frame, not bit-exact). Details and the exact change/test/result per task: `experiments/EXP-053-overnight-speed-and-memory/REPORT.md`.

## 4. REELMIND PROFILE COMPILER (ready)
`python3 -m reelmind_chip profile --video input.mp4 --profile target_profile.json --out output/ --key-file KEY` — full manual: `docs/PROFILE_COMPILER.md`.
- reads the Target Profile **including free-text comments**, validates it, cross-checks the comments against the measured video, **refuses** on errors and un-acknowledged contradictions (`--ack-conflicts`);
- chooses the chip mode by documented rules (defaults, declared crop to a multiple of 8, audio only if ≥ 10.4 s, pilots opt-in/auto, CRF) — each decision with its evidence in `profile.json`; there is deliberately **no rule that maps audience answers to marker parameters** (no experiment supports one); the payload stays version + 28-bit id + CRC;
- writes `profile.json` (job id, content id, video facts, Target Profile, chip config, encoder version/commit/file hashes, success criteria, timeline, status; key fingerprint only) and `registry.json` (marker id ↔ job ↔ profile hash);
- embeds with the existing encoder, then **verifies the result**: blind + closed-set decode by the chip, the **clean-room independent decoder** (EXP-041b, separate process), a **negative control** on the unmarked source, source sha256 unchanged, frame size/count/duration/audio preserved, PSNR/SSIM guards, audio decoders when the audio was marked, pilot route when pilots were used, optional local robustness proxies. Success = the independent decoder recovers the job's id; an encoder that exits 0 without a readable marker ends `failed` with exit code 1 (tests: marker missing, wrong id, encoder raising);
- exit codes 0 verified / 1 not verified / 2 refused. 26 tests (`tests/test_profile_compiler.py`).

### Real run (the documented command, `docs/examples/demo_run/`)
Input: synthetic 12 s 720×1280 30 fps clip with AAC audio (not user data); Target Profile: the fictional `docs/examples/target_profile.example.json`; `--robustness`.
Result **verified** (job `RM-20261213-052208-043c`, content id 237132840): all 20 checks OK — chip blind CRC/id OK, closed-set accepted (score 5536 vs threshold 431), **independent video decoder id OK, independent audio decoder id OK**, chip audio OK, negative controls (chip and independent) not detected, source unchanged, 360/360 frames, 12.0 s, audio stream kept, **PSNR 44.4 dB, SSIM 0.994**, size 1.25× of the source; robustness proxies (informational): x264 CRF33 ✔, 75 % scale + CRF28 ✔ (z 21.1 / 25.6).
Time: analysis 1.0 s · **embed 36.1 s** (video + audio marking with closed-loop level search) · **verification 56.1 s** · total 93.3 s. The marked video itself is `demo-output/RM-…/t12_marked.mp4` (git-ignored; 7.9 MB). A second run on a rotation-90 clip is also `verified` (display size 192×320 recognised, PSNR 39 dB).

## 5. Tests run
- baseline (c246c1d, pristine worktree): 96 passed, 209 s.
- final (this branch): **137 passed** in 214 s = 96 existing + 15 hardening (7 defect tests + 8 speed/memory-equality tests; 12 of the 15 fail on c246c1d) + 26 compiler.
- workspace tests: 26 passed (after the deliberate lock re-issue below).
- Existing experiment results untouched; the 52 experiments were not rerun (not needed: the output of the changed code paths is byte/JSON-identical).

## 6. Changes outside the chip's logic
- `reelmind_chip/profile_options.json` + `target_profile.py`: the questionnaire definition and rules moved from the workspace into the package (stdlib only); `REELMIND-WORKSPACE/config/profile_options.json` is now a link to it and `wslib` delegates to it (workspace tests pass).
- **Workspace chip lock deliberately re-issued** (`ws.py chip-lock --reissue`): the chip files changed on purpose in a reviewed commit, so the old lock is kept as `chip/CHIP.lock.c246c1d.json` and the new one (30 files at 66a01f6) records its predecessor. Without this the workspace's «chip unchanged» test would (correctly) fail.

## 7. What failed or went wrong (not hidden)
- My first baseline test run was invalid (I edited code while it ran) and was killed; the valid baseline was rerun on a pristine worktree.
- First VFR test construction used an invalid ffmpeg expression; the VFR hypothesis turned out **not** to be a defect.
- The first streamed-geometry test failed because a 320×192 clip does not sync pilots at all — the same on the old code (not a regression); the test now uses 640×384.
- A third of the planned speed ideas was rejected (vectorised DCT); `detect --geometry` is not faster (only leaner) and `embed` uses more RAM with threads.
- All timings are single runs on one synthetic clip.

## 8. Remaining limitations
- H3–H5 untested: nothing says anything about Instagram ingestion or ranking. No human perception test (PSNR/SSIM are only sanity guards). Robustness proxies are ffmpeg re-encodes, not Instagram's pipeline.
- The compiler's keyword checks of the comments are heuristic; pilot/audio rules are policy from lab measurements on a handful of clips.
- The independent decoder lives in `experiments/EXP-041b…/independent/decoders` (research scripts); if that folder is missing the compiler **fails closed** (`independent_video_decode` fails → status failed). It decodes the delivered file only at the original canvas (no geometry search).
- Embedding is slow for long audio (closed-loop level search): ≈ 3 s per video second on this machine.
- The artifact page (REELMIND // WORKSPACE) was not changed; the compiler is a CLI.
- Local commits only (3 on this branch since be4754f); the repository is public and pushing was not authorised.

## 9. Recommended next stage
1. Human perception test with real participants (`experiments/human_test/README.md`), now that pilots and audio levels can be generated reproducibly through the compiler.
2. Use the compiler on the user's own real videos (Android → workspace → CLI on the machine where Claude runs) and collect the `profile.json` / report per video.
3. If wanted: speed up `geometry.estimate` (the 24 s of `--geometry`) as its own experiment; give the compiler a `--independent-geometry` check.
4. Platform pilot P1 only with explicit permission, own test account, after step 1 (`docs/PLATFORM_PILOT_PROTOCOL.md`).
5. When you allow it: `git push -u origin claude/reelmind-engineering-hardening-1797137622`.
