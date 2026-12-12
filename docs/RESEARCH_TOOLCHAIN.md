# REELMIND Research Toolchain

## 1. Agent Research Skills (external toolkit)
Upstream: https://github.com/lingzhi227/agent-research-skills

The upstream repository advertises 31 Claude Code research skills, including:
- Discovery: github-research, deep-research, literature-search, literature-review, idea-generation, novelty-assessment, research-planning.
- Methods: atomic-decomposition, algorithm-design, math-reasoning, symbolic-equation.
- Experiments: experiment-design, experiment-code, code-debugging, data-analysis.
- Research outputs: paper-writing-section, related-work-writing, survey-generation, paper-to-code, figure-generation, table-generation, citation-management, backward-traceability, latex-formatting, paper-compilation, excalidraw-skill, self-review, paper-revision, rebuttal-writing, slide-generation, paper-assembly.

### Install in Claude Code
Run in the project terminal:
```bash
npx skills add lingzhi227/agent-research-skills -g -a claude-code
```
Then follow the upstream post-install setup instructions in its README. It uses scripts and optional Python dependencies; review them before execution.

### Licensing / provenance note
The upstream repository did not expose a LICENSE file at the time this integration was prepared. Therefore its skill source files are NOT copied or redistributed in this repository. Install directly from the upstream project only after reviewing its current contents and licensing. This repository contains an integration reference, not a vendored copy.

## 2. Claude Autoresearch (vendored)
Upstream: https://github.com/renanserpa/claude_autoresearch
The project-local skill, two required protocol references, slash command, and MIT license are copied under:
- `.claude/skills/autoresearch/`
- `.claude/commands/autoresearch.md`
- `third_party/claude-autoresearch/LICENSE`

The upstream project has more optional subcommands and reference files than were imported. The installed default loop is supported by the imported skill and its autonomous-loop/results-logging references. Do not assume every upstream subcommand was installed.

## 3. REELMIND orchestration
Use `.claude/skills/reelmind-autonomous-rd/SKILL.md` as the project-level orchestrator. It routes research, implementation, testing, and platform claims through the existing REELMIND Master rules.

## 4. Important operating limits
Autoresearch optimizes a measurable local metric; it cannot discover or guarantee a proprietary platform ranking mechanism by itself. Define a meaningful metric and guard tests before starting. Prefer bounded experiments, clean Git state, explicit file scope, and human approval for external side effects.
