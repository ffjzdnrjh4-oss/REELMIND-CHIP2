# Causal Experiments and Statistics for REELMIND

## 1. Question before metric
Write one falsifiable question. Distinguish:
- Can the local detector recover the marker?
- Does the marker survive processing?
- Does a visible/semantic feature alter audience response?
- Does the platform extract a specific representation?
- Does that representation change recommendation decisions?

These are different estimands. An observed performance difference cannot answer all of them.

## 2. Pre-registration
Before collecting outcomes, record:
- hypothesis and mechanism;
- target population and unit of analysis;
- treatment and control;
- randomization/blocking procedure;
- primary outcome and definition;
- secondary/exploratory outcomes;
- sample size and minimum detectable effect;
- exclusion rules and missing-data handling;
- observation window;
- statistical model and multiplicity correction;
- replication plan and stopping rule.

Do not rewrite hypotheses after seeing data without labelling the work exploratory.

## 3. Experimental design
Prefer randomized assignment whenever feasible and permitted. If randomization is unavailable, use matched designs with an explicit causal diagram and state the weaker assumptions.

For matched creative variants, hold constant or document:
- creator/account and account history;
- topic, script, duration, hook, visual quality, and edit;
- music/audio rights and audio trend;
- caption and hashtags except when deliberately treated;
- call-to-action, collaborator tags, and disclosure;
- posting window, geography, and language;
- promotion, moderation/eligibility, and platform changes.

Avoid uploading exact duplicate content in ways that violate platform rules. Use genuinely distinct but matched creative assets and randomize assignment to conditions when possible.

Account-level and post-level outcomes are often dependent. Posting more variants does not automatically create independent observations. Consider creator/account blocking, temporal effects, and interference.

## 4. Outcomes
Choose a single primary outcome, such as non-follower reach per eligible post or a prespecified watch-time measure. Define denominator and exposure window.

Report secondary metrics separately:
- reach and impressions/plays;
- non-follower reach;
- average watch time and completion;
- shares, saves, profile visits, follows;
- aggregate audience composition when platform insights expose it.

Do not substitute a secondary outcome after the primary outcome fails.

## 5. Analysis
Use effect sizes and uncertainty:
- difference in means or proportions where assumptions fit;
- regression adjustment for prespecified baseline covariates;
- matched-pair analysis where pairs are genuine;
- bootstrap at the independent randomization unit;
- randomization/permutation inference when assignment permits it;
- robust/clustered standard errors for clustered observations;
- difference-in-differences only when its assumptions (especially parallel trends) are plausible and assessed.

Do not choose a model because it produces the smallest p-value. Check distributions, outliers, missingness, and metric definitions first.

## 6. Power and sample-size rationale
Use the equations in `mathematics-and-measurement.md`. Pilot data can estimate variance, but pilot results should not be treated as confirmatory. Include attrition, clustering, repeated measures, and multiple testing in the final calculation when material.

If the required sample is infeasible, report the study as exploratory and avoid a definitive null or positive claim.

## 7. Bias and confounding checklist
- selection into treatment or publishing conditions;
- account/creator history and audience;
- topic and content-quality differences;
- trend/audio novelty and seasonality;
- time-of-day / day-of-week effects;
- platform changes, moderation, eligibility or recommendation restrictions;
- exposure/position effects;
- repeated viewers and interference between posts;
- metric sampling, suppression, and delayed updates;
- optional stopping and multiple comparisons.

## 8. Tool use
DoWhy can help formalize causal assumptions and refutation tests. It does not make an observational study causal by itself. SciPy, statsmodels, scikit-learn, and suitable Bayesian libraries can support estimates; choose a method because its assumptions match the design.

## 9. Report format
- Question and preregistered hypothesis.
- Design, population, randomization unit, and timeline.
- Raw sample counts, exclusions, and missingness.
- Primary estimate, interval, and practical interpretation.
- Secondary outcomes, clearly marked.
- Robustness, heterogeneity, and multiplicity handling.
- Alternative explanations and unverified mechanism.
- Replication status and highest evidence gate attained.
- Null, negative, ambiguous, and positive results.
