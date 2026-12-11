# Multi-Agent Orchestration Protocol

## Goal
Use specialist agents to improve coverage and independent review without creating a swarm that repeats work, consumes context, or reaches consensus by imitation.

## Roles
- **Research analyst:** primary-source discovery, source verification, paper review, evidence register proposals.
- **Recommender architect:** conceptual pipeline, retrieval/ranking model designs, local surrogate baselines, recommender evaluation.
- **Media engineer:** media parsers, multimodal feature extraction, marker encoders/decoders, robustness tests.
- **Experiment statistician:** estimand, DAG, design, power, metrics, analysis, interpretation limits.
- **Independent auditor:** adversarial review, checks sources and code independently, tries to falsify the conclusion.

## Dispatch rules
1. Parallelize only independent questions or artifacts.
2. Give each agent the project objective, exact files to read, question, allowed write scope, expected output, and evidence standard.
3. Ask agents to return facts, sources, assumptions, unresolved issues, and next steps — not just conclusions.
4. For source audits, require exact passage/URL, date, platform surface, and claim boundary.
5. For coding tasks, keep one implementer responsible for a file set; do not let multiple agents concurrently edit the same files.
6. Keep researcher/auditor tasks read-only unless an explicit change request is given.
7. Require independent review for high-impact technical claims, security changes, and experimental conclusions.
8. The master agent reconciles disagreement and remains responsible for the integrated answer.
9. If evidence conflicts, preserve the disagreement; do not average incompatible claims.
10. If subagents are unavailable, run the roles sequentially and label the work as a single-agent review.

## Agent output contract
Every delegated output must include:
- task and scope;
- files/sources inspected;
- findings with evidence labels;
- method and limitations;
- unresolved questions;
- recommendation and confidence;
- proposed edits (not silently committed unless assigned).

## Parallel execution pattern
- Research lane: official sources and related literature.
- Design lane: candidate architecture and failure modes.
- Verification lane: challenge assumptions and identify confounders.
- Integration lane: master synthesizes findings into one spec and task plan.

Do not parallelize tightly coupled edits, sequential experiments, or tasks sharing mutable state without explicit coordination.

## Quality control
- Use independent prompts and separate context for a true second opinion.
- Require counterarguments and a falsification attempt.
- Check citations and code directly rather than trusting agent summaries.
- Track duplicate effort and stale outputs.
- Do not claim that several agents agreeing constitutes scientific replication.
