# REELMIND CHIP

An evidence-led research and engineering project studying how observable properties of short-form video may relate to content classification and recommendation on Instagram Reels.

## Research premise
The project investigates whether changes to visible text, captions, audio, video frames, and file-level metadata correlate with differences in distribution and audience composition.

A proposed hidden textual marker or “chip” that directly instructs Instagram's algorithm is **unverified**. This repository distinguishes documented platform behavior from hypotheses and experimental observations.

## Start here
- [REELMIND Master Skill](.claude/skills/reelmind-master/SKILL.md) — unified research and engineering entry point.
- [System architecture and evidence gates](.claude/skills/reelmind-master/references/system-architecture-and-gates.md).
- [Trusted Skills, tools, and models registry](.claude/skills/reelmind-master/references/trusted-skills-tools-and-models.md).
- [Core Claude Skill](.claude/skills/reelmind-core/SKILL.md)
- [Roadmap](ROADMAP.md)
- [Research standards](documentation/RESEARCH_STANDARDS.md)
- [Experiment template](experiments/EXPERIMENT_TEMPLATE.md)
- [Source register](research/SOURCE_REGISTER.md)
- [Security policy](SECURITY.md)
- [HANDOFF](HANDOFF.md) — current state and next steps.
- [Project audit](docs/PROJECT_RESEARCH_AUDIT.md), [Marker spec](docs/MARKER_SPECIFICATION.md), [Validation report](docs/VALIDATION_REPORT.md), [Experiment protocol](docs/EXPERIMENT_PROTOCOL.md), [Competing architectures](docs/COMPETING_ARCHITECTURES.md)

## Principles
1. Measure before claiming.
2. Change one variable at a time where feasible.
3. Preserve raw observations and document transformations.
4. Use reputable, maintained dependencies.
5. Respect platform rules, privacy, and data access limits.
6. Never promise reach, virality, or algorithmic control.

## Current status (2026-12-12)
A local marker prototype exists (`reelmind_chip/`, 96 tests) with 52 pre-registered experiments (`experiments/EXP-001…052`, index in `docs/EXPERIMENT_INDEX.md`). Evidence ladder: H0 encoded VERIFIED; H1 survives transforms PARTIAL (generic ffmpeg re-encodes, HEVC/AV1/multi-generation chains, scale, rotation, mirror, screen-record chain and Reels-style edits; **not** Instagram's pipeline); H2 independent decode PARTIAL (our detectors plus two blinded clean-room decoders written from `docs/CLEAN_ROOM_SPEC.md`); **H3 platform ingestion, H4 controlled effect, H5 repeatability NOT TESTED**. **No human imperceptibility result exists** (the test kit is in `experiments/human_test/`; visibility is judged only by unvalidated proxies). No mechanism for directly controlling Instagram's recommendation system has been demonstrated, and no documented platform reader for a creator-defined marker was found (`research/SOURCE_REGISTER.md`, META-010/011). Final lab-hardening report (Russian): [`docs/FINAL_REPORT_LAB_HARDENING.md`](docs/FINAL_REPORT_LAB_HARDENING.md); chosen architecture on measured results: [`docs/COMPETING_ARCHITECTURES.md`](docs/COMPETING_ARCHITECTURES.md).

Reports: [Evidence report](docs/RESEARCH_EVIDENCE_REPORT.md), [Architecture](docs/REELMIND_CHIP_ARCHITECTURE.md), [Recommendation-effect status](docs/RECOMMENDATION_EFFECT_REPORT.md), [Platform pilot protocol (not run)](docs/PLATFORM_PILOT_PROTOCOL.md), [Forecaster spec (not implemented)](docs/FORECASTER_SPEC.md).

CLI (key via `--key-file` or `REELMIND_KEY`, never commit keys): `python -m reelmind_chip embed|detect|preflight|autotune`; `detect` options: `--align --canvas WxH` (crop/pad), `--geometry` (pilot sync; `--sync-frames`, default 200), `--dihedral` (flips / 90° rotations without pilots), `--ids` (closed-set), `--audio [--audio-rate-scan]`, `--joint`; `embed --pilots 0.6|0.45 --audio-db auto`.
