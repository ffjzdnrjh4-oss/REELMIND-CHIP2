# HANDOFF — REELMIND CHIP (rewritten 2026-12-12, end of the lab-hardening phase)

Read this first when resuming. Do not reload all skills; `reelmind-master` routes to the one needed. Do not re-read the registered literature (UP-001..012, META-001..011, WM-001/002) without a concrete question.

## Where work stopped
- Branch `claude/reelmind-lab-hardening-1797069989` (all committed and pushed; **no PR opened**, none was requested). Earlier branch `claude/reelmind-chip-research-*` holds the first night's work; `claude/reelmind-live-*` = the LIVE monitoring panel (PR #1, paused by user decision, do not resume).
- **Nothing was published to Instagram, no account was used, no external action was taken.** The user's own video is session-ephemeral and was never committed.
- This phase (user instruction: strengthen the LAB technology before any Instagram trial) produced EXP-029b … EXP-052 (EXP-049 stopped early, superseded by EXP-050), two independent clean-room decoders, the human-test kit generator, a chosen architecture on measured results (`docs/COMPETING_ARCHITECTURES.md` §5, `docs/REELMIND_CHIP_ARCHITECTURE.md`) and the Russian report `docs/FINAL_REPORT_LAB_HARDENING.md`.

## Evidence ladder (unchanged in kind, stronger in breadth)
H0 encoded **VERIFIED** · H1 survives transforms **PARTIAL** (generic ffmpeg edits on 12 sources incl. 1080p and vertical; not Instagram's pipeline) · H2 independent decode **PARTIAL** (two blinded clean-room decoders: video 28/28, audio 22/22 marked files, 0/24 false detections; they were built from our own specification and one implementer iterated on the test files) · **H3 platform ingestion NOT TESTED · H4 controlled effect NOT TESTED · H5 repeatability NOT TESTED.** No documented H3 path exists (META-010/011). Every visibility/audibility statement is an unvalidated proxy; **no human test has been run** (kit ready, needs participants).

## What exists (`reelmind_chip/`)
payload (48 bit = 4 version + 28 id + CRC-16) · spec/layout (key-derived) · DCT · embedder (spread spectrum, block-activity gain, luma only) · detector (blind) · fec (rate-1/2 K=7 soft Viterbi) · closed_set (codebook detection with per-file null) · geometry (key-derived pilot constellation, `N_LOCAL_MAXIMA = 24`) · pipeline (decode, closed-set, geometric) · audio_marker / **audio_v2** (whitened STFT detector, non-coherent layout sync, `MAX_LAG_S = 12`, `autotune_level`) · **audio_rate** (joint lag + time-scale search, opt-in) · fusion (joint audio+video) · perceptual (Watson D and audibility proxies) · tune (video autotune) · registry/signature · lab (experiment harness) · cli (`embed`, `detect`, `preflight`, `autotune`; `--audio-db auto`, `--pilots`, `--geometry`, `--sync-frames`, `--audio-rate-scan`, `--no-plain-fallback`; key via `--key-file`/`REELMIND_KEY`).
Tests: `python3 -m pytest -q tests` (96 passed, 3.5 min; ~4 min on an idle 4-core machine).

## Experiments
One line each in `docs/EXPERIMENT_INDEX.md`; every experiment has a pre-registered `config.json`, `run.py`, `analyze.py`, raw `results.jsonl`, `results-table.md`, `REPORT.md`. Errata: `experiments/ERRATA-cockatoo-seek.md` (corrupted excerpts of EXP-029…033, clean re-runs EXP-029b/033b done), `experiments/ERRATA-audio-null-selection.md`, `experiments/errata/`. Explorations: `experiments/explorations/{temporal_luma, audio_tempo, scale_boundary, audio_echo_hiding}`.

## Chosen architecture (measured; see `docs/COMPETING_ARCHITECTURES.md`)
Video: spread spectrum in the 8×8 block-DCT domain (luma, 10 key-derived positions, activity gain, rate-½ FEC) + closed-set detection where ids are known; optional key-derived pilot constellation (K12; amplitude 0.6 for ≤ 3-s clips, 0.45 for ≥ 8-s clips with `--sync-frames 200`; `N_LOCAL_MAXIMA = 128` + constellation-search fallback, EXP-050) for rotation/scale/crop/zoom/blurred-background/PiP ≳ 0.8×/screen-record; **flips and 90° rotations: `detect --dihedral` on the unpiloted marker (EXP-050, 63/64)**. Audio: DSSS 500–4000 Hz, whitened detector v2 with non-coherent sync, per-host level autotune; optional time-scale scan. Optional joint decoding. Rejected on measurements: QIM, tile layout, Watson-driven amplitude, informed embedding, chroma-plane embedding, echo hiding, temporal luma channel.

## Open limits (do not claim these solved)
No H3–H5 evidence · no human perception result · generic ffmpeg ≠ Instagram · α 8 costs ×1.4–2.3 file size and Watson D 2.2–9.9 depending on the source · pilots cost visibility proxy and size and are weak for low-resolution 3-s clips, rot 3° + 0.9× + CRF 30 (13/16), Ken-Burns zoom, PiP below ≈ 0.6× (not tested in EXP-052) and a two-step 0.56× downscale chain (EXP-051: 12/16) · audio: time-scale errors above 0.15 %, pitch-preserving tempo edits, replaced audio, noise-like hosts at fixed low levels · projective warps beyond ≈ 3 % keystone · the post-hoc −48 dB audio floor is not validated out of sample · libvmaf absent (needs approval) · Video Seal / torch blocked (provenance review + approval).

## Next (ordered by value; items 1–3 need the user)
1. **Human perception tests** with real participants: `experiments/human_test/README.md` (`make_kit.py` builds the kit from the user's own content; `analyze_human.py` scores responses). Decides whether any α / pilot / audio level is acceptable.
2. **Platform pilot P1** (`docs/PLATFORM_PILOT_PROTOCOL.md`) only on the user's own test account, after human tests and with explicit permission; it is the only route to H3/H4. Not started.
3. Optional approvals: libvmaf (objective quality), torch + Video Seal weights for a literature-level comparison (provenance and licence review first).
4. Engineering: an outer coarse loop for larger audio time-scale errors; multi-copy combining inside `audio_rate`; `geometry.py` duplicate-peak filter should keep the best-coherence duplicate (review nit; not changed because EXP-046 validated the shipped code).
5. Forecaster (`docs/FORECASTER_SPEC.md`) only after real analytics exist.

## Resume commands
`python3 -m pytest -q tests` · experiments: `cd experiments/EXP-0NN-*/ && python3 run.py [--workers N] && python3 analyze.py` (corpus in `$REELMIND_CORPUS_DIR`, default `/tmp/corpus`, audio hosts in `/tmp/aud_corpus*`; none of it is in the repo; EXP-042 builds `/tmp/exp042` for EXP-043/046/050/051; EXP-052 builds `/tmp/exp052`). Environment: Python 3.13, numpy, ffmpeg 6.1.1, 4 CPUs, no GPU/scipy/cv2/torch.

## Update 2026-12-13 (overnight engineering phase) — read `docs/OVERNIGHT_ENGINEERING_REPORT.md`
Branch `claude/reelmind-engineering-hardening-1797137622` (local only, not pushed): rotation/input-error fixes, speed/memory work (EXP-053, byte-identical output), **REELMIND PROFILE COMPILER** (`python3 -m reelmind_chip profile …`, `docs/PROFILE_COMPILER.md`), workspace chip lock re-issued deliberately. Tests: 137 passed (`python3 -m pytest -q tests`, ≈ 3.5 min). Backups: tags `backup/before-overnight-hardening`, `backup/chip-before-workspace`. Evidence stage unchanged (H0–H2).
