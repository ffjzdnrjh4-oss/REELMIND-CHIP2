---
name: reelmind-experiment-statistics
description: Design preregistered experiments and rigorous statistical analyses for REELMIND marker hypotheses, including randomization, sample size, causal inference, confounding, uncertainty, and reproducible reporting.
---

# REELMIND Experiment Statistics

## Mission
Determine whether an observed effect is real, practically meaningful, repeatable, and attributable to the treatment under explicit assumptions. Do not turn correlation into causation.

## Required reading
- `.claude/skills/reelmind-master/references/causal-experiments-and-statistics.md`
- `.claude/skills/reelmind-master/references/mathematics-and-measurement.md`
- `.claude/skills/reelmind-intelligence/references/experiment-program.md`

## Mandatory protocol
1. State the causal question and estimand.
2. Draw a DAG or list assumptions.
3. Identify the unit of randomization and the unit of analysis.
4. Define treatment, controls, primary outcome, observation window and exclusions.
5. Estimate the minimum detectable effect and sample size before outcome collection.
6. Randomize or block where feasible; otherwise justify a matched observational design and its limitations.
7. Predefine the model and multiple-comparison procedure.
8. Inspect missingness, metric distributions, dependence and outliers.
9. Report effect size, interval, raw counts and practical relevance.
10. Replicate; preserve null, negative and inconclusive findings.

## Required interpretation labels
- Randomized causal evidence under stated conditions.
- Matched/adjusted association under stated assumptions.
- Exploratory association.
- Inconclusive / underpowered.
- No detectable effect at the study's resolution.

Do not describe a non-significant result as proof of no effect unless the design and interval support a meaningful equivalence conclusion.

## Output
Return preregistration, analysis plan, reproducible code/notebook, metric definitions, result tables, confidence intervals, sensitivity checks, limitations and evidence-gate status.
