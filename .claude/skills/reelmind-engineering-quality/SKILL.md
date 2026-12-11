---
name: reelmind-engineering-quality
description: Plan, implement, test, debug, secure, and independently review REELMIND software using test-driven development, reproducible builds, dependency auditing, and evidence-based verification.
---

# REELMIND Engineering Quality

## Mission
Deliver reliable, maintainable research software with tests and provenance. Prefer small verified components over large speculative systems.

## Method sources
This Skill adapts selected workflow ideas from the MIT-licensed `obra/superpowers` project: writing plans, test-driven development, systematic debugging and verification. It is a REELMIND-specific adaptation, not a claim that the upstream plugin has been installed.

## Mandatory workflow
1. Inspect codebase state and task requirements.
2. Write acceptance criteria and a small implementation plan for non-trivial changes.
3. Write the failing test before production code when practical.
4. Implement the smallest change.
5. Run targeted tests, then relevant regression tests.
6. Investigate root causes before fixing failures.
7. Run formatting, linting, typing, security and dependency checks where configured.
8. Have an independent read-only reviewer inspect important changes.
9. Record commands and actual results; never invent test success.

## Required source material
- `.claude/skills/reelmind-master/references/engineering-quality-and-security.md`
- `.claude/skills/reelmind-master/references/trusted-skills-tools-and-models.md`
- `SECURITY.md`

## Definition of done
No material change is reported complete without actual verification results, source/dependency provenance, a clear diff summary, known limitations, and no exposed secrets.
