#!/usr/bin/env bash
set -euo pipefail

# Run from the repository root. These commands fetch skills from their
# explicit upstream maintainers and install them for Claude Code only.

npx skills add anthropics/skills --skill frontend-design -a claude-code
npx ui-ux-pro-max-cli init --ai claude
npx skills add vercel-labs/agent-skills --skill react-best-practices -a claude-code
npx skills add vercel-labs/agent-skills --skill composition-patterns -a claude-code
npx skills add vercel-labs/agent-skills --skill web-design-guidelines -a claude-code
npx skills add anthropics/skills --skill webapp-testing -a claude-code
npx skills add emilkowalski/skills --skill emil-design-eng -a claude-code

printf '\nWeb development skills installation commands completed.\n'
printf 'Review .claude/skills/ and the upstream skill files before using scripts or adding dependencies.\n'
