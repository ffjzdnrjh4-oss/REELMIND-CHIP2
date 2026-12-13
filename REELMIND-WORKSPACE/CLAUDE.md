# REELMIND-WORKSPACE — instructions for any Claude agent working in this folder

This folder wraps the EXISTING REELMIND CHIP (`../reelmind_chip`) into one job flow. **Do not edit, move, copy or "improve" the chip here**
(`python3 ws.py chip-info` must keep saying «без изменений»; `tests/test_workspace.py::test_chip_files_unchanged_against_lock` enforces it).
The only way the baseline moves is a deliberate, reviewed chip commit followed by `python3 ws.py chip-lock --reissue` (the old lock is kept as `chip/CHIP.lock.<commit>.json`; the new one records its predecessor). That was done once, for the overnight hardening commit (see `../docs/OVERNIGHT_ENGINEERING_REPORT.md`). The questionnaire rules now live in `../reelmind_chip/target_profile.py` (+ `profile_options.json`, linked as `config/profile_options.json`) and are shared with `python3 -m reelmind_chip profile`.
Chip development happens elsewhere, later. Project rules in `../CLAUDE.md` still apply (no Instagram-effect claims without evidence, no secrets in the repo).

## Where things are
| path | what |
|---|---|
| `chip/` | read-only links to the chip (`reelmind_chip`, `docs`) + `CHIP.lock.json` (sha256 of every chip file at integration time) |
| `config/profile_options.json` | the ONE definition of the questionnaire (used by the interface and by `wslib.validate_profile`) |
| `uploads/<JOB>/original.*` | the user's original video, read-only, never overwritten |
| `profiles/<JOB>.json` | the questionnaire answers |
| `jobs/<JOB>/` | `job.json` (status + history), `validation.json`, `analysis.json`, `result.json`; `jobs/_registry.json` maps marker ids to jobs |
| `processed-videos/<JOB>/<JOB>_marked.mp4` | result |
| `reports/<JOB>.md` | report (Russian) |
| `interface/` | `index.tpl.html` + `build.py` -> `dist/index.html` (the private Claude artifact page) |
| `.secrets/marker.key`, `.local/` | marker key, artifact slug, export scratch. Git-ignored. Never print or commit. |

User data directories are git-ignored: the repository is public.

## Job protocol (statuses: submitted → confirmed → analysing → needs_clarification | ready → processing → done | failed)
The user works from a phone in the artifact (slug in `.local/artifact.json`). The artifact's database is the shared channel:
`jobs/<JOB>` is written by the page (video asset id + sha256 + questionnaire + `confirmedAt` + optional `clarification`);
`jobstate/<JOB>` is written by you; `workspace/state` + `chipfiles/*` describe the chip. Nothing starts before `confirmedAt` is set.

1. **Pull** — `db_query jobs` (artifact tools), find jobs with `confirmedAt` and no `jobstate`, or with a newer `clarification`.
   `db_get as_file` the job; `read_asset` the video in 4 MiB parts (they are saved to disk; join with `cat`).
   `python3 ws.py ingest <dump.txt> <part1> <part2> ...` verifies sha256/size, stores the original read-only, validates the questionnaire.
2. **Read it for real** — `ws.py probe/validate <JOB>`; extract frames with ffmpeg and LOOK at them (contact sheet); read every answer.
   Compare what is in the video with audience, language, interests and goals. List contradictions and missing information.
3. **Analyse** — write `analysis.json` (fields: summary, observed, audience_fit, decision `proceed|clarify`, issues[{severity,text}], questions[], conflicts_ack{code:text}, chip_params{audio:auto|off,pilots:0..1}) and run `ws.py analyse`.
   The gate refuses `proceed` while validation errors exist or a rule-detected conflict is not acknowledged. If anything is contradictory or insufficient: `clarify` + questions, STOP before processing.
4. **Publish status** — `ws.py export job <JOB> [--message ...]`, then `db_write_files set jobstate/<JOB>`.
5. **Process** — only when status is `ready`: `ws.py process <JOB>` (long: run in the background and poll). It prepares the file if needed (rotation metadata / sizes not a multiple of 8 / VFR),
   runs the existing `python3 -m reelmind_chip embed`, then verifies with `detect` (blind + closed-set), a negative control on the unmarked file, ffprobe integrity and PSNR/SSIM, and writes the report.
6. **Deliver** — `upload_asset` the marked mp4 (≤ 32 MiB), `ws.py export job <JOB> --asset '{"id","url","name","size"}'`, write `jobstate/<JOB>`. Also refresh `ws.py export chip` -> `workspace/state` (heartbeat) when you sync.
   If the result exceeds 32 MiB say so; the file stays in `processed-videos/`.

## Honesty rules
- The questionnaire does NOT change the chip's algorithm. It decides proceed/clarify, the run parameters, and the registry link (marker id ↔ job ↔ profile).
- A recovered marker is H0–H2 (local). No statement about Instagram ingestion or ranking (H3–H5 are untested).
- Never invent analysis: say what you saw. Report limits (audio < 10.4 s is not marked; the chip needs frame sizes divisible by 8; Instagram re-encodes).
- Do not push to Git, do not publish user videos anywhere except the user's private artifact.
