# HANDOFF — REELMIND CHIP (updated 2026-12-12)

Read this first when resuming. Do not reload all skills; load only the one needed for the step (`reelmind-master` routing table says which). Do not re-read papers already registered (UP-001..012, META-001..009) without a concrete question.

## Where work stopped
- Branch `claude/reelmind-chip-research-*` (from `origin/main` `c265f4a`): prototype + EXP-001 + docs. Not yet merged; PR for it not yet opened.
- Separate branch `claude/reelmind-live-*` = REELMIND LIVE monitoring panel, **PR #1 open** (CI: no workflow triggered; unrelated to research). No more monitoring work planned.
- A literature-scan agent was **stopped by the user before writing anything**. Literature scan outstanding.
- Last step done: EXP-001 test analysis + docs. Next step: see "Next".

## Evidence gates (honest status)
H0 encoded VERIFIED · H1 survives PARTIAL (generic ffmpeg re-encodes only) · H2 independent decode PARTIAL (own decoder) · **H3 platform ingestion NOT TESTED · H4 effect NOT TESTED · H5 repeatability NOT TESTED**.

## Studied so far
- Repo audit: `docs/PROJECT_RESEARCH_AUDIT.md` (main had only skills/docs, no code/tests/experiments; skill validator + CI were failing — fixed in `59b3564`).
- Existing literature base (not re-read): 12 papers + 9 Meta sources in `research/SOURCE_REGISTER.md`; conclusion: nothing shows a creator-embedded hidden marker steers Instagram ranking.
- Uploaded video (not in repo): 38.8 s, 1280x720, 30 fps, H.264 3.1 Mbps, AAC stereo, 9 scene cuts, dark monochrome kinetic typography, SHA-256 prefix `cc81f9d97e96230f`. Upload path is session-ephemeral (`/root/.claude/uploads/...`); the user must re-supply it.
- **Sources opened 2026-12-12 (main agent, 3 pages, `research/SOURCE_REGISTER.md` META-010, META-011, WM-001):**
  - Meta (Feb 2024, modified Apr 2025): reads C2PA/IPTC "AI generated" markers on **images** to **label** AI content; says it cannot yet detect such signals in other companies' **video/audio**; admits invisible markers can be stripped. Labelling only — nothing about ranking or custom creator markers.
  - Instagram creators blog: eligibility includes "no visible watermarks"; duplicates are detected by **audio+visual matching** and only the original is recommended. Nothing about invisible markers/metadata as ranking input.
  - Video Seal (arXiv 2412.09492): published neural baseline (96 bit, PSNR 48 dB on SA-V, combined-transform bit acc. 0.73). Authors warn PSNR/SSIM/VMAF do not capture video artifacts. Not comparable to EXP-001; not installed or run.
  - **Net: no documented H3 path found.** The only documented marker-reading is C2PA/IPTC AI-provenance for images. H3 stays NOT TESTED and may not be observable from outside; it could only show up indirectly through H4.
  - Not done: later (2025-26) Meta announcements were not searched; Pixel Seal (arXiv 2512.16874) is an unopened lead; Video Seal repo licence/weights terms not read.

## Built (`reelmind_chip/`, 15 tests pass: `python3 -m pytest -q tests`)
payload (48-bit, CRC-16) · spec/layout (key-derived) · DCT · embedder (SS, QIM) · **independent** detector (+crop alignment search) · video_io (ffprobe/ffmpeg pipes) · transforms (10 ffmpeg transforms) · metrics (PSNR/SSIM via ffmpeg). Specification: `docs/MARKER_SPECIFICATION.md`.

## Experiments and results
EXP-001 (pre-registered, `experiments/EXP-001-marker-ss-vs-qim/`, report `docs/VALIDATION_REPORT.md`): held-out clips, n=16/cell. SS α=8: exact recovery 16/16 on all 10 transforms. QIM Δ=24: 16/16 on 8, 8/16 at CRF33, 0/16 on scale+24fps+CRF28. Controls: 0/80 unmarked, 0/160 wrong-key false detections. Cost: SS +34% file size, SSIM_Y 0.954. H_B2 as stated was **falsified** (QIM equals SS at scale 0.75).

## Decisions and reasons
- Primary candidate for local work: B1 SS (best robustness). Reason: EXP-001 only; not a platform claim.
- Selection rule rewarded max strength → α=8 likely over-strong; revise in EXP-002 (minimise distortion subject to a robustness target).
- No new dependencies installed (scipy/cv2/torch/OCR/ASR absent) — needs user approval + licence review.
- Docs placed in `docs/` (+ `research/`, `experiments/`) to match repo layout.

## Known gaps / risks
Imperceptibility unverified (proxy only, dark content, no human test, no VMAF) · generic transforms ≠ Instagram · video-channel only · single source video · aspect/rotation/screen-record untested · QIM combo failure cause unexplained · H4 needs very large samples (`docs/EXPERIMENT_PROTOCOL.md` §4) · platform tests need the user's authorised account and official Insights (none used).

## Next (ordered by value)
1. ~~Literature/doc check~~ DONE for three primary sources (see above). Optional later: search for newer Meta statements on video provenance (2025-26).
2. EXP-002: operating-point sweep (min strength meeting robustness target), visual-diff + flicker proxies, QIM combo diagnostic.
3. EXP-003: aspect change 16:9→9:16 and other geometry failures; consider geometry-invariant design.
4. Only then: pilot design for platform experiment (needs user's account/analytics decision).
Deferred, not created empty: `RESEARCH_EVIDENCE_REPORT.md`, `REELMIND_CHIP_ARCHITECTURE.md`, `RECOMMENDATION_EFFECT_REPORT.md`, semantic engine (A), target-views forecaster.

## Resume commands
`python3 -m pytest -q tests` · `cd experiments/EXP-001-marker-ss-vs-qim && python3 run.py dev|test --src <video> [--ops '{"ss":8,"qim":24}']` · `python3 analyze.py dev|test`. Tools verified: ffmpeg 6.1.1 (x264/x265, psnr/ssim), Python 3.13, numpy, pandas, pytest; 4 CPUs, no GPU.
