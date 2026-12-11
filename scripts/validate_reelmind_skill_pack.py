#!/usr/bin/env python3
"""Validate the REELMIND Claude Code Skill and agent pack using only stdlib."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".claude" / "skills"
AGENTS = ROOT / ".claude" / "agents"

def fail(message: str) -> None:
    print(f"FAIL: {message}")
    raise SystemExit(1)

def parse_frontmatter(path: Path) -> tuple[str, str]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        fail(f"{path.relative_to(ROOT)}: missing opening YAML frontmatter")
    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        fail(f"{path.relative_to(ROOT)}: missing closing YAML frontmatter")
    fm = "\n".join(lines[1:end])
    name = re.search(r"(?m)^name:\s*([a-z0-9][a-z0-9-]*)\s*$", fm)
    description = re.search(r"(?m)^description:\s*(\S.*)$", fm)
    if not name:
        fail(f"{path.relative_to(ROOT)}: missing/invalid name")
    if not description:
        fail(f"{path.relative_to(ROOT)}: missing description")
    return name.group(1), description.group(1).strip()

def check_unique(paths: list[Path], label: str) -> None:
    seen: dict[str, Path] = {}
    for path in paths:
        name, _ = parse_frontmatter(path)
        if name in seen:
            fail(f"duplicate {label} name {name}: {seen[name]} and {path}")
        seen[name] = path
    print(f"PASS: {len(paths)} {label} files have valid, unique frontmatter")

def require_paths(relative_paths: list[str]) -> None:
    missing = [p for p in relative_paths if not (ROOT / p).is_file()]
    if missing:
        fail("missing required project files: " + ", ".join(missing))
    print(f"PASS: {len(relative_paths)} required project paths exist")

def main() -> None:
    skill_files = sorted(SKILLS.glob("*/SKILL.md"))
    agent_files = sorted(AGENTS.glob("*.md"))
    if not skill_files:
        fail("no project Skills found")
    if not agent_files:
        fail("no project agents found")
    check_unique(skill_files, "Skill")
    check_unique(agent_files, "agent")

    required = [
        "CLAUDE.md",
        ".claude/skills/reelmind-master/SKILL.md",
        ".claude/skills/reelmind-master/references/system-architecture-and-gates.md",
        ".claude/skills/reelmind-master/references/mathematics-and-measurement.md",
        ".claude/skills/reelmind-master/references/recommender-systems-playbook.md",
        ".claude/skills/reelmind-master/references/multimodal-and-marker-lab.md",
        ".claude/skills/reelmind-master/references/causal-experiments-and-statistics.md",
        ".claude/skills/reelmind-master/references/agent-orchestration.md",
        ".claude/skills/reelmind-master/references/engineering-quality-and-security.md",
        ".claude/skills/reelmind-master/references/trusted-skills-tools-and-models.md",
        ".claude/skills/reelmind-platform-audit/SKILL.md",
        ".claude/skills/reelmind-media-lab/SKILL.md",
        ".claude/skills/reelmind-intelligence/SKILL.md",
        "research/SOURCE_REGISTER.md",
        "SECURITY.md",
    ]
    required.extend(
        f".claude/agents/{name}.md"
        for name in (
            "reelmind-research-analyst",
            "reelmind-recommender-architect",
            "reelmind-media-engineer",
            "reelmind-experiment-statistician",
            "reelmind-independent-auditor",
        )
    )
    require_paths(required)

    master = (ROOT / ".claude/skills/reelmind-master/SKILL.md").read_text(encoding="utf-8")
    for token in ("H0", "H5", "Verified", "Hypothesis", "Definition of done"):
        if token not in master:
            fail(f"master Skill is missing mandatory concept: {token}")
    project = (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    if ".claude/skills/reelmind-master/SKILL.md" not in project:
        fail("CLAUDE.md does not route REELMIND work to the master Skill")
    print("PASS: master routing and evidence guardrails are present")
    print("REELMIND Skill pack validation passed.")

if __name__ == "__main__":
    main()
