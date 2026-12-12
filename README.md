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
A local marker prototype exists (`reelmind_chip/`, 53 tests) with 22 pre-registered experiments (`experiments/EXP-001…022`). Evidence ladder: H0 encoded VERIFIED; H1 survives re-encodes PARTIAL (generic ffmpeg/ABR only); H2 independent decode PARTIAL (own detector only); **H3 platform ingestion, H4 controlled effect, H5 repeatability NOT TESTED**. No mechanism for directly controlling Instagram's recommendation system has been demonstrated, and no documented platform reader for a creator-defined marker was found (`research/SOURCE_REGISTER.md`, META-010/011).

Reports: [Evidence report](docs/RESEARCH_EVIDENCE_REPORT.md), [Architecture](docs/REELMIND_CHIP_ARCHITECTURE.md), [Recommendation-effect status](docs/RECOMMENDATION_EFFECT_REPORT.md), [Platform pilot protocol (not run)](docs/PLATFORM_PILOT_PROTOCOL.md), [Forecaster spec (not implemented)](docs/FORECASTER_SPEC.md).

CLI (key via `--key-file` or `REELMIND_KEY`, never commit keys): `python -m reelmind_chip embed|detect [--align --canvas WxH]|preflight|autotune`.
