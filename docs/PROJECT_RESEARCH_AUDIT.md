# PROJECT RESEARCH AUDIT — REELMIND-CHIP2

Audit date: 2026-12-12. Scope: `origin/main` at `c265f4a` plus work on branch `claude/reelmind-chip-research-*`. Every statement below was checked in this environment unless marked *(unverified)*.

## 1. What was implemented before this iteration (main)
- **Knowledge/orchestration layer only.** 160 commits (2026-12-11 and 2026-12-12, one author account): 38 skill directories under `.claude/skills/` (REELMIND-specific: master, core, intelligence, platform-audit, media-lab, marker-lab, recommender-engineering, experiment-statistics, engineering-quality, autonomous-rd, agent-coordination; imported/adapted: Superpowers set, ECC-style engineering skills, Autoresearch, Anatomy), 5 project agents, 1 slash command (`/autoresearch`).
- Documentation: `README.md`, `CLAUDE.md`, `ROADMAP.md`, `SECURITY.md`, `documentation/RESEARCH_STANDARDS.md`, `docs/RESEARCH_TOOLCHAIN.md`, `docs/AUTONOMOUS_RD_SETUP.md`, `experiments/EXPERIMENT_TEMPLATE.md`, `research/SOURCE_REGISTER.md` (12 uploaded papers UP-001..012, 9 official Meta sources META-001..009, tool candidates, skill sources).
- Tooling: `scripts/validate_reelmind_skill_pack.py` + GitHub Action `validate-reelmind-skills.yml`.
- **No executable research code, no tests, no experiments, no data** existed in `main` (only `experiments/EXPERIMENT_TEMPLATE.md`).

## 2. Technologies connected before this iteration
Skills/agents as above. Tools in the register (OpenCV, PySceneDetect, PaddleOCR, Tesseract, Whisper, librosa, Transformers, FAISS, TorchRec, DoWhy, MLflow, DVC, MMAction2) are **candidates, not installed**.

## 3. Hypotheses studied before this iteration
None experimentally. The H0–H5 evidence ladder and falsification questions exist as documentation (`reelmind-intelligence/references/marker-signal-evidence.md`). The 12-paper review concludes that no supplied paper shows a creator can steer Instagram's recommender with a hidden payload.

## 4. Confirmed vs unconfirmed (state at audit)
| Item | Status |
|---|---|
| Skill pack structure valid | **Was failing**: 15 `SKILL.md` files had HTML comments before the YAML frontmatter; validator exited 1 and CI was red on `main` for the latest runs checked (e.g. `c265f4a`). Fixed on this branch (commit `59b3564`); validator passes locally. CI result on the fixed branch is not yet observed. |
| Any marker encoded / survives / decodes | Not tested before EXP-001 |
| Platform ingestion (H3), recommendation effect (H4), repeatability (H5) | NOT TESTED; no data |

## 5. Missing components (vs the mission)
Video ingestion (now: `probe`, frame I/O — done, minimal) · multimodal analysis (OCR/ASR/embeddings: **absent**) · semantic representation JSON (**absent**) · marker generation (**done for luma**, no audio/metadata channel) · detection (**done**) · transformation catalogue (**done**, generic ffmpeg) · quality engine (PSNR/SSIM only; **no VMAF, no human study**) · analytics engine (**script-level only**) · prediction module for target views (**absent, deliberately deferred**) · platform experiments (**not started; need user's authorized account/analytics**).

## 6. Technical obstacles (verified)
- Environment: Python 3.13, numpy 2.5.3, Pillow, pandas, pytest; **missing**: scipy, OpenCV, torch, librosa, matplotlib, tesseract, sox, ffmpeg `libvmaf`. FFmpeg 6.1.1 with libx264/libx265/libvpx/AAC/Opus and `psnr`/`ssim` filters. 4 CPUs, 15 GB RAM, no GPU. Installing packages requires provenance/licence review and user approval (repo rule), so none were installed.
- Network allow-list: arXiv/Meta file hosts are not guaranteed reachable; one attempted host (`dl.fbaipublicfiles.com`) was refused by the proxy. Web search tools exist but a literature scan has **not** been completed (the delegated agent was stopped by the user before writing results).
- H3–H5 need platform telemetry/analytics that this environment does not have. Instagram's internal feature extraction is not observable.
- Project agents (`reelmind-*`) were not directly invokable in the current session environment (agent types unavailable); no agent results are claimed.
- One source video only (user-supplied, 38.8 s, 720p30 H.264, monochrome kinetic typography); stored outside the repo, referenced by SHA-256 prefix `cc81f9d97e96230f`.
- Statistical feasibility of H4 is severe: see `EXPERIMENT_PROTOCOL.md` §4.

## 7. Related, separate work (not part of REELMIND CHIP research)
REELMIND LIVE monitoring panel lives on branch `claude/reelmind-live-*`, PR #1 (open). No further monitoring work is planned in the research track.
