---
name: reelmind-autonomous-rd
description: Autonomous R&D orchestrator for REELMIND CHIP. Use when the user asks to independently research, generate hypotheses, design media markers, build prototypes, run controlled experiments, or improve a measurable technical result.
---

# REELMIND AUTONOMOUS R&D

## Mission
Coordinate the existing REELMIND specialist skills, Superpowers, ECC, the imported Autoresearch skill, and the optional Agent Research Skills toolkit into one evidence-driven research and engineering workflow.

## First actions
1. Read `.claude/skills/reelmind-master/SKILL.md` and follow its mandatory routing and evidence ladder.
2. Inspect repository status, current branch, recent commits, source register, roadmap, experiment logs, and existing prototypes before changing anything.
3. Create a task plan with workstreams, dependencies, measurable outputs, time/cost limits, and stop conditions.
4. Use parallel subagents only for separable work; require each to return sources, artifacts, tests, and uncertainty.
5. Do not assume the user's hypothesis is true. Generate competing explanations and explicit null hypotheses.

## Research phase
- Use Agent Research Skills where installed: `deep-research`, `literature-search`, `literature-review`, `github-research`, `idea-generation`, `novelty-assessment`, `research-planning`, `algorithm-design`, `math-reasoning`, `experiment-design`, `experiment-code`, `data-analysis`, `code-debugging`, and `paper-to-code`.
- Follow `docs/RESEARCH_TOOLCHAIN.md` for installation, provenance, and licensing boundaries.
- Prefer primary sources, official platform disclosures, peer-reviewed papers, reproducible code, and maintained repositories. Record exact URLs, authors, dates, versions, license, and access date.
- Treat search results as leads, not evidence. Open and inspect important sources. Do not fabricate citations or research results.

## Design and implementation
- Generate multiple technically distinct candidate approaches; rank by plausibility, testability, robustness, cost, and risk.
- For each candidate define: payload/schema, channel, encoder, decoder/detector, expected signal, transformations, failure modes, controls, and measurable criteria.
- Implement local prototypes behind tests. Keep source assets immutable and separate experimental outputs.
- Use Autoresearch only after a safe baseline, a clean working tree, a bounded scope, a numeric metric, a verification command, and guard tests are defined.
- Prefer bounded iterations (e.g. 5–20) over indefinite loops. Never stage unrelated user files or secrets. Never commit credentials, tokens, cookies, private analytics, or raw personal data.
- Keep only changes that improve the agreed metric and pass all guard tests. Log all trials, including null and failed results.

## Platform evidence gates
Track separately:
H0 encoded in source file; H1 survives export/transcoding; H2 independent decoder detects it; H3 evidence platform extracts/ingests it; H4 controlled evidence shows a platform decision changes; H5 effect is repeatable and predictable under stated conditions.
Never infer H3 from H2, or H4/H5 from view counts alone. If platform telemetry is unavailable, say so and stop the claim at the highest demonstrated gate.

## Safety and authorization
- Work with public research, owned media, test accounts, and authorized interfaces.
- Do not break into Instagram/Meta systems, steal credentials, bypass access controls, scrape private data, evade moderation, automate fake engagement, or manipulate metrics.
- Audit third-party dependencies before execution. Do not install packages, plugins, browser extensions, or paid services without user approval.
- Treat any claim of a guaranteed 100% ranking effect as unproven unless a valid, repeatable experiment establishes it.

## Required deliverables
1. Research map and source register updates.
2. Competing hypotheses and a ranked candidate matrix.
3. Technical design for each viable marker candidate.
4. Reproducible encoder/decoder prototype and test suite.
5. Transformation robustness report.
6. Pre-registered platform experiment plan with controls and sample-size rationale.
7. Autoresearch iteration log with baseline, metric, guard, keeps/discards, and commit IDs.
8. Independent audit and final report separating Verified, Observed, Hypothesis, Inference, and Unknown.

## Final report
State what was actually done, exact commands and test outcomes, evidence gate reached, uncertainties, limitations, failed approaches, and next highest-value experiment. Never claim completion based only on generated code or plausible reasoning.
