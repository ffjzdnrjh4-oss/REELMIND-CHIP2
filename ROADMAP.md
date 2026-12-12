# REELMIND CHIP Roadmap

## Phase 0 — Foundations
- [x] Establish the REELMIND Master Skill and specialist project agents.
- [x] Add mathematical, recommender, multimodal-marker, causal-experiment, orchestration, and engineering-quality playbooks.
- [x] Audit initial upstream Skills, open-source tools, licenses, and adoption criteria.
- [x] Create project repository and evidence-led core skill.
- [x] Establish source register and research standards.
- [x] Define a reproducible local development environment (ffmpeg + numpy; tests in `tests/`; see HANDOFF.md).
- [~] Experiment log: EXP-001 recorded (`docs/EXPERIMENT_PROTOCOL.md`); data dictionary still missing.

## Phase 1 — Platform and recommender research
- [x] Collect official Instagram/Meta explanations of ranking and recommendation.
- [x] Review recommender-system fundamentals and multimodal content understanding.
- [x] Separate documented platform signals from assumptions about hidden internals.

## Phase 2 — Media analysis toolkit
- [x] Build a metadata inspection pipeline (`reelmind_chip.video_io.probe`; minimal).
- [ ] Add frame sampling and OCR extraction.
- [ ] Add audio/transcript analysis where lawful and available.
- [x] Record transformations and validate outputs with tests (`reelmind_chip/transforms.py`, 15 tests). OCR/ASR/frame-semantics still open.

## Phase 3 — Controlled experiments
- [ ] Define baseline content and controlled treatments.
- [ ] Predefine metrics and collection windows.
- [ ] Run repeated trials and document confounders.
- [ ] Analyze uncertainty; publish null and negative results too.

## Phase 4 — Evaluation and iteration
- [ ] Replicate promising observations.
- [ ] Test whether effects survive platform transcoding and upload processing.
- [ ] Decide whether any marker-related hypothesis has measurable support.
- [ ] Document limitations and next steps.

## Gate
Do not describe a “chip” as working unless independent, repeatable experiments support the specific mechanism claimed.

## Status note (2026-12-12)
Evidence stage reached: H0 VERIFIED, H1/H2 PARTIAL (local, generic transforms, own decoder). H3/H4/H5 NOT TESTED. See HANDOFF.md, docs/VALIDATION_REPORT.md.
