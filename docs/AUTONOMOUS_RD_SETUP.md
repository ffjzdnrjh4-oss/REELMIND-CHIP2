# REELMIND Autonomous R&D Integration

This repository integrates two complementary research/iteration tools:
1. Agent Research Skills — external toolkit, installed directly from upstream because no license was found to permit vendoring.
2. Claude Autoresearch — project-local copy under `.claude/skills/autoresearch`, with MIT license retained.

## Claude Code setup
1. Open this repository in Claude Code.
2. Run `/reload-skills` (or restart the session if the command is unavailable).
3. Review `docs/RESEARCH_TOOLCHAIN.md`.
4. If you choose to install the external research toolkit, run the documented `npx skills add ...` command in the project terminal and inspect the installer/dependencies first.
5. Start a project-wide task by invoking the `reelmind-autonomous-rd` skill.
6. Start the bounded improvement loop with `/autoresearch` only after the goal, scope, metric, verify command, guard, and iteration limit are explicit.

## Suggested first task
Ask the orchestrator to audit the repository and produce a research plan first. Do not immediately launch an unbounded optimization loop or claim a platform effect before H3/H4 evidence exists.
