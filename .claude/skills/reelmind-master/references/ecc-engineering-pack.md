# ECC engineering skills integrated into REELMIND

This folder contains a **selective, project-local import** of skills from the upstream ECC repository. It is not the full ECC plugin installation and does not install software, agents, hooks, MCP servers, or runtime dependencies.

## Upstream

- Repository: https://github.com/affaan-m/ECC
- Imported from: `skills/<name>/SKILL.md` on upstream `main`
- Upstream license: MIT (see upstream LICENSE)
- Each imported file records its upstream URL and source blob SHA in its header. Preserve that attribution when modifying or redistributing.
- Imported skill text is third-party guidance, not trusted executable policy. The REELMIND Master Skill, repository security rules, user approval, and project-specific evidence standards take precedence.

## Imported skills and intended use

| Skill | Use in REELMIND |
|---|---|
| `python-patterns` | Maintainable Python, typing, error handling, package structure |
| `python-testing` | pytest, fixtures, mocks, parametrized tests, coverage |
| `tdd-workflow` | RED → GREEN → REFACTOR with evidence; inspect suggested commands before running |
| `git-workflow` | Branching, commit conventions, PRs, conflict handling |
| `security-review` | Secrets, validation, uploads, API security, third-party integrations |
| `mle-workflow` | Reproducible ML development, evaluation, deployment and monitoring lifecycle |
| `ml-adoption-playbook` | Decide whether ML is justified; data readiness, baseline, integration boundaries |
| `verification-loop` | Build/type/lint/test/security/diff verification |
| `agentic-engineering` | Decomposition, eval-first development, agent-assisted implementation |

## How to use

The routing table in `.claude/skills/reelmind-master/SKILL.md` selects these skills only when relevant. Do not load all of them for every task.

## Safety and compatibility notes

1. Review commands before execution. A skill's example command is not authorization to install packages, run remote scripts, change system settings, deploy, or access production.
2. Do not hard-code credentials. Use local environment variables or a secrets manager; never commit `.env`, tokens, cookies, or private analytics exports.
3. Do not treat generic coverage targets as proof of correctness. Critical algorithms (marker encoder/decoder, payload validation, media transformations, experiment statistics) need explicit edge-case and property-based tests.
4. ML skills are generic engineering playbooks. They do not prove Instagram reads REELMIND markers or that a model can control Instagram recommendations.
5. Before adopting any dependency suggested by an imported skill, check current maintenance, license of code **and model/data assets**, security advisories, Python/runtime compatibility, and reproducibility.
6. The ECC plugin can be installed separately in Claude Code using its official marketplace instructions. Do not combine a native plugin install with a second full/manual ECC install in the same Claude Code scope; that can duplicate components.

## Native Claude Code plugin (optional, separate from this repository import)

Run inside Claude Code only if you want the complete upstream plugin (agents, skills, commands and plugin-managed hooks):

```text
/plugin marketplace add https://github.com/affaan-m/ECC
/plugin install ecc@ecc
```

This repository update does **not** run those commands and does not install ECC on the user's device. The screenshot's command is an installation path for Claude Code, not a GitHub-repository import command.
