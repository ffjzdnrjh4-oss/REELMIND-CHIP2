# EXPERIMENT PROTOCOL — REELMIND CHIP

## 1. Rules for every experiment
Hypothesis, metrics, selection rule and stop rules are committed **before** the run; parameters are tuned on a dev split only; one test run; nulls and failures are reported; raw outputs (`results-*.jsonl`) kept; source files immutable and referenced by SHA-256. Local experiments never replace platform experiments (H3–H5).

## 2. Local experiments
| ID | Question | Status | Where |
|---|---|---|---|
| EXP-001 | Luma marker: SS vs QIM robustness to generic re-encodes | **DONE** (H0/H1/H2 partial) | `experiments/EXP-001-marker-ss-vs-qim/`, results in `VALIDATION_REPORT.md` |
| EXP-002 (planned) | Minimum-distortion operating point + imperceptibility proxies (strength sweep vs a robustness target, SSIM/flicker, visual diff) | NOT STARTED | — |
| EXP-003 (planned) | Failure modes: aspect change (16:9→9:16), large crop, screen recording, rotation | NOT STARTED | — |

## 3. Platform experiment design (NOT STARTED; needs the account owner's authorisation, official Insights only)
Groups: A no marker · B sham marker (valid format, wrong key; same bitrate/PSNR footprint as C) · C REELMIND CHIP · D C + improved semantic consistency. Comparable videos, fixed publishing rules/time slots, randomised order, no purchased views, bots or coordinated engagement, no automated posting without separate permission. Primary metric to be pre-registered after a pilot (candidates: non-follower reach at 48 h, completion rate); secondaries per the mission list. Analysis: effect size with CI, bootstrap, Bayesian comparison, blocks as random effects.

## 4. Feasibility warning (illustrative arithmetic, assumptions stated)
Per-arm sample size for a two-sided 5% test at 80% power on log-views, n = 2(1.96+0.84)²σ²/δ²:
| detectable effect | σ(log views)=0.8 | 1.0 | 1.5 |
|---|---|---|---|
| +20% views | 303 | 473 | 1063 |
| +50% | 62 | 96 | 215 |
| +100% | 21 | 33 | 74 |
σ values are **assumptions, not measurements**; real view counts are heavy-tailed and drift over time. With 4 arms, a single account's output makes small effects (<+50%) practically undetectable. A pilot must estimate σ first; if infeasible, report H4 as "cannot be tested at this scale" instead of inferring from a few videos.

## 5. Evidence status
H0 VERIFIED · H1 PARTIALLY VERIFIED (generic ffmpeg) · H2 PARTIALLY VERIFIED (own decoder) · H3 NOT TESTED · H4 NOT TESTED · H5 NOT TESTED.
