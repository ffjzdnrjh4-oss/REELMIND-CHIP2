#!/usr/bin/env bash
set -euo pipefail

# Run from the repository root. Each command fetches one named skill from
# its explicit upstream repository and installs it for Claude Code only.

npx skills add anthropics/skills --skill frontend-design -a claude-code
npx skills add nextlevelbuilder/ui-ux-pro-max-skill --skill ui-ux-pro-max -a claude-code
npx skills add vercel-labs/agent-skills --skill react-best-practices -a claude-code
npx skills add vercel-labs/agent-skills --skill composition-patterns -a claude-code
npx skills add vercel-labs/agent-skills --skill web-design-guidelines -a claude-code
npx skills add anthropics/skills --skill webapp-testing -a claude-code
npx skills add emilkowalski/skills --skill emil-design-eng -a claude-code

printf '\nWeb development skills installation commands completed.\n'
printf 'Review .claude/skills/ and the upstream skill files before using scripts or adding dependencies.\n'
