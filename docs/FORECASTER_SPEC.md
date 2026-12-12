# Views forecaster — specification (NOT IMPLEMENTED; no data exists)

Purpose: give a creator a *calibrated range* for the reach of a planned post from the account's own official analytics. It is a descriptive planning aid. **It does not estimate, and must never claim, an effect of the REELMIND marker or of any technique; it must never promise a number of views.**

## Inputs (all from the owner's own official Insights export; no scraping, no third-party data, no purchased or fake engagement)
Per post: publish time, duration, caption length, audio id class (original/trending/none), format, follower count at publish, reach and non-follower reach at fixed horizons (24 h, 48 h, 7 d), watch-time and completion where available, marker arm (none/sham/marker) if an experiment is running.

## Model (planned, simplest-first)
1. Baseline: empirical quantiles of log(reach@48h) over the last N posts (N ≥ 30), with an exponential recency weight. Output the 10/50/90 % quantiles.
2. Conformal wrapper: split-conformal intervals on log-reach with a rolling calibration set, so that the stated coverage is checked against held-out recent posts (report empirical coverage, not nominal).
3. Optional covariates only if they beat the baseline in rolling-origin evaluation (pinball loss, coverage, interval width): follower count, duration, posting hour, topic cluster. No black-box model unless it wins that comparison.

## Hard rules (the tool refuses otherwise)
- Fewer than 30 eligible posts → refuse; show the posts available and what is missing.
- Heavy-tail honesty: show the 90 % upper quantile and the mean/median gap; never show the mean alone.
- The output sentence is fixed: "In similar past posts of this account, 80 % of the 48-h reach values fell between A and B; this is not a prediction of this post and not a target." A user-supplied "target views" can only be compared to the distribution (the percentile it would sit at), never turned into a plan that "achieves" it.
- The marker arm is a covariate for the *pre-registered* H4 analysis (`docs/RECOMMENDATION_EFFECT_REPORT.md`); the forecaster does not report a marker effect.
- Rolling-origin backtest and coverage table are shipped with every forecast; a drift flag fires when recent coverage falls more than 10 points below nominal.

## Validation before any use
Backtest on the account's history with rolling origin; accept only if empirical 80 % interval coverage is within 70-90 % across the last 5 folds and the median forecast beats the naive last-N-median by pinball loss. Otherwise report "no reliable forecast".
