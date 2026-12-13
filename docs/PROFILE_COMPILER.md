# REELMIND PROFILE COMPILER

An intelligent layer **over the existing chip** (`reelmind_chip`): it does not add a marker, change the 48-bit payload or replace any algorithm. It turns *one video + one Target Profile* into *one verified job*.

```
python3 -m reelmind_chip profile --video input.mp4 --profile target_profile.json --out output/ --key-file ~/.reelmind/marker.key
```
Evidence level: local laboratory, **H0–H2** only. Nothing here shows that Instagram/Meta reads, ingests or ranks on the marker (H3–H5 untested); the human viewing test and a platform pilot remain separate stages that depend on the user.

## What it does (in this order; each step is written to `profile.json`)
1. **Video analysis** (`profile_compiler.analyse_video`): duration, size, display orientation (phone rotation metadata is honoured), fps and VFR flag, exact frame count (decoded, not metadata), codecs, bitrate, audio codec / sample rate / channels / duration.
2. **Target Profile** (`target_profile.py`): reads *all* answers and the free-text comments, validates them (errors block the job), and cross-checks the comments against the measured video (e.g. «без звука» while the file has audio → **conflict**). Conflicts stop the job until you re-run with `--ack-conflicts`; they are then listed in `profile.json` and the report. The questionnaire definition is `reelmind_chip/profile_options.json` (the workspace page uses the same file).
3. **Configuration choice** (`choose_config`) — only existing chip capabilities, each decision with its rule and evidence in `profile.json → decisions`:

| parameter | rule |
|---|---|
| video marker | chip defaults: strength 8.0, floor 0.05, 10 positions, mid band, FEC (override: `--strength/--floor`) |
| frame size not a multiple of 8 | declared **crop** of ≤ 7 px (no rescale; near-lossless CRF 12) → `prepared_source.mp4`; `--no-prepare` refuses instead |
| audio marker | `--audio auto` (default): only if the file has ≥ 10.4 s of audio (the chip's own minimum), level `auto` (EXP-040); otherwise skipped **with the reason recorded** |
| geometry pilots | `--pilots off` (default, opt-in); `auto`: 0.6 for clips < 8 s, 0.45 + 200 sync frames for ≥ 8 s (EXP-043/046/048), refused on canvases < 640×384 (not exercised below; 320×192 did not sync) |
| export | x264 CRF 18 (`--crf`), preset medium, yuv420p; marked audio AAC 128k, otherwise the source audio stream is copied |
| Target Profile → marker | **no rule**: no experiment links audience answers to a marker parameter, so none is applied. The profile is metadata only. |

   If the file cannot be served by any existing mode (fewer than 12 frames, unusable size, invalid options) the job is **refused** (exit code 2) and nothing is embedded.
4. **Embedding** with the existing encoder (`cli.embed`, frame-level worker threads, output identical to the serial run).
5. **Verification of the result** (below), then `report.json` / `report.md` (Russian) and the final status.

## Outputs (`<out>/<JOB>/`)
| file | content |
|---|---|
| `profile.json` | job id `RM-YYYYMMDD-HHMMSS-xxxx`, content id, video facts + sha256, Target Profile (answers, manual comments, validation, conflict acknowledgement), chip config + decisions, encoder record (version, git commit/dirty, sha256 of the chip files, python/numpy/ffmpeg), key **fingerprint only**, success criteria, timeline, status, timings, verification, limits |
| `<name>_marked.mp4` | the result |
| `report.md`, `report.json` | per-check table, timings, limits |
| `prepared_source.mp4` | only if a crop was needed |

`<out>/registry.json` links marker id ↔ job ↔ profile hash. **The payload carries only version + 28-bit content id + CRC-16**; no audience data is ever embedded. The content id is derived from `sha256(job id | video hash)` (reproducible; re-salted on a registry collision).
The source video is never modified (its sha256 is re-checked after the run). A job never overwrites an earlier job folder. Keep `--out` **outside the git repository** (videos and profiles are user data).

## Verification — what "success" means
Status `verified` requires **all** of the following (`success_criteria` in `profile.json`):
- source file unchanged (sha256); output decodable with the same frame size, **frame count** and duration; audio stream present when the source has one; PSNR ≥ 35 dB and SSIM ≥ 0.95 against the (prepared) source — sanity guards against gross damage (a scrambled-frames bug once gave 16 dB), not perceptual claims;
- chip blind decode: CRC-16 and version OK, **decoded id == the job's id**; chip closed-set identification accepts that id (per-file calibrated null; 16 candidate ids);
- the **clean-room independent decoder** (EXP-041b, written from `docs/CLEAN_ROOM_SPEC.md` without the chip code; run in a separate `python3 -I` process) recovers the same id;
- **negative control**: the unmarked source is *not* detected, by the chip nor by the independent decoder;
- if the audio was marked: the chip's and the independent audio decoder both recover the id; if pilots were used: the pilot route reads the delivered file.

Informational only (`--robustness`): local re-encodes x264 CRF 33 and 75 % scale + CRF 28 — whether the id survives *these ffmpeg proxies*; not Instagram's pipeline. Size ratio over 3× is a warning.
If the encoder raises, produces no file, or the marker cannot be read back, the job ends `failed`, the report says why, and the exit code is **1** — never a false success. Exit codes: 0 verified · 1 processed but not verified · 2 refused (input/config error).

## Options
`--video --profile --out` (required) · `--key-file | REELMIND_KEY | --key` · `--job-id` · `--audio auto|off` · `--pilots off|auto|AMP` · `--crf` · `--strength --floor` · `--ack-conflicts` · `--no-prepare` · `--robustness` · `--workers` (or `REELMIND_WORKERS`) · `--plan-only` (analyse + validate + write `profile.json`, embed nothing).

## Target Profile file
JSON, schema `reelmind.profile.v1` (see `docs/examples/target_profile.example.json`, a **fictional** example): `gender, age, geo(+geo_text), language(+language_text), topics(+topics_text), goals(+main_goal), description (≥ 15 chars), extra`. Option ids are in `reelmind_chip/profile_options.json`.

## Known limits
- Keyword cross-checks of the comments are heuristic and fire only on explicit statements (audio / orientation / duration); a human must still read the comments.
- Pilot and audio rules are policy built from lab measurements on a few clips, not guarantees (see EXP-043/046/048, EXP-040).
- Embedding takes ≈ 3 s per second of 720p video with audio marking (12 s clip: 36.5 s embed + 57 s verification with every check and both robustness proxies); long clips scale linearly.
- No human perception test, no platform test; the compiler cannot say anything about recommendations.
