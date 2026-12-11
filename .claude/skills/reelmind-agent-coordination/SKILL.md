---
name: reelmind-agent-coordination
description: Coordinate Claude Code specialist subagents for REELMIND research, architecture, media engineering, experiments, implementation, and independent review with clear scopes and reproducible handoffs.
---

# REELMIND Agent Coordination

## Mission
Use a small number of focused agents as specialist contributors. Keep the master Skill responsible for the final integrated result.

## Required reading
- `.claude/skills/reelmind-master/references/agent-orchestration.md`
- `.claude/skills/reelmind-master/SKILL.md`

## Workflow
1. Decompose the task into independent workstreams.
2. Select only the specialist roles needed.
3. Provide each agent exact scope, input paths, output format, permissions, and stop conditions.
4. Avoid concurrent writes to shared files.
5. Request source-level evidence and explicit uncertainty.
6. Use independent auditing for consequential changes.
7. Integrate and reconcile all outputs centrally.
8. If agents cannot be run, complete the same role checks sequentially.

## Delegation safeguards
- Research and auditor agents default to read-only.
- Do not pass secrets, private account exports, or unnecessary personal data.
- Do not accept unreviewed code, citations, or claims from agents.
- Parallel agreement is not independent scientific replication.
- Keep an execution ledger for multi-step work and record which agent produced each artifact.

## Done
Each delegated task has an auditable deliverable; the master has checked the output against source files and actual test results.
