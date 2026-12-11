---
name: reelmind-recommender-engineering
description: Design, compare, prototype, and evaluate recommender-system components for REELMIND research, including embeddings, retrieval, ANN, ranking, sequential models, multi-objective optimization, and evaluation.
---

# REELMIND Recommender Engineering

## Mission
Develop local, transparent recommender research prototypes that test whether video features carry useful information for a stated task. Do not claim to reproduce or control Instagram's proprietary systems.

## Required reading
- `.claude/skills/reelmind-master/references/recommender-systems-playbook.md`
- `.claude/skills/reelmind-master/references/mathematics-and-measurement.md`
- `.claude/skills/reelmind-intelligence/references/instagram-platform-architecture.md` for platform-specific assertions
- `.claude/skills/reelmind-intelligence/references/uploaded-paper-review.md` and batch 2 review when relevant

## Workflow
1. Define the prediction/retrieval/ranking task and target label.
2. Confirm dataset provenance, terms, population, timestamps, and leakage risks.
3. Establish a simple baseline before deep or generative models.
4. Separate content understanding, candidate retrieval, ranking, and re-ranking.
5. Use time/user/item-aware splits appropriate to the scientific question.
6. Measure calibration, performance, coverage, diversity, and subgroup errors.
7. Run ablations to isolate feature contributions.
8. Record compute cost, latency, model revision, seed and configuration.
9. Compare against a local baseline, not a speculative Instagram implementation.
10. Have the independent auditor challenge leakage, metric choice, and overclaiming.

## Model progression
Rule baseline → linear/GBDT baseline → embeddings + simple classifier → two-tower retrieval → sequence model → multimodal fusion/listwise ranking. Move to the next stage only when the current model's limitations justify it.

## Guardrails
- Do not infer proprietary platform use from a model trained on public data.
- Do not confuse click/watch prediction with user satisfaction.
- Do not use future events or post-outcome features in training.
- Do not cherry-pick test results or tune on the test set.
- Use authorized data and platform-provided insight only.

## Output
Return task definition, data provenance, baseline, model architecture, splits, metrics, ablations, limitations, reproducible commands, and tests.
