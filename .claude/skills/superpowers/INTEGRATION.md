# Superpowers integration

Source: https://github.com/obra/superpowers

Imported into this repository as individual Claude Code skills under `.claude/skills/`:
- brainstorming
- diagnosing-superpowers
- dispatching-parallel-agents
- executing-plans
- finishing-a-development-branch
- receiving-code-review
- requesting-code-review
- subagent-driven-development
- systematic-debugging
- test-driven-development
- using-git-worktrees
- using-superpowers
- verification-before-completion
- writing-plans
- writing-skills

The original upstream license is retained at `third_party/superpowers/LICENSE` (MIT). Upstream skill content and attribution are preserved in the imported files.

## Use in REELMIND

The REELMIND Master Skill routes tasks to these skills when relevant. This is a project-local copy of the skill instructions; it does not install the upstream Claude Code plugin, hooks, or marketplace integration. The canonical upstream installation method for Claude Code is:

```text
/plugin install superpowers@claude-plugins-official
```

Do not install both the native plugin and the copied skills into the same Claude Code scope without first checking for duplicate skill names and triggers. For this repository, use the project-local skills already committed here.

Superpowers is a workflow methodology, not a different model or a guarantee of deeper reasoning. It improves process discipline: clarify requirements, design before implementation, plan small tasks, use TDD, debug systematically, review changes, and verify claims before completion.

Imported third-party instructions remain subordinate to REELMIND's security, scientific-evidence, privacy, and user-approval requirements.
