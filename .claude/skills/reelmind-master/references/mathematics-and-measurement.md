# Mathematics and Measurement Foundations

This is a task-oriented syllabus for REELMIND. Learn and apply only what the current experiment or model requires. Never add equations as decoration: define variables, assumptions, estimands, and units.

## 1. Linear algebra and embeddings
Required topics: vectors, matrices, norms, dot products, matrix multiplication, eigenvectors/SVD, projections, rank, normalization, sparse and dense representations.

For vectors x and y:
- Dot product: xᵀy.
- Euclidean distance: ||x-y||₂.
- Cosine similarity: cos(x,y) = (xᵀy) / (||x||₂ ||y||₂).

Use for comparing text, frame, audio, and video embeddings. Record encoder name, checkpoint/revision, preprocessing, normalization, and dimension. Similarity is model-relative; it is not proof that Instagram uses the same embedding.

For multi-modal fusion, compare early fusion, late fusion, and aligned cross-attention. Normalize or calibrate modality scores before weighted combination; missing-modality handling must be explicit.

## 2. Probability and statistical inference
Required topics: random variables, conditional probability, Bayes' rule, distributions, expectation, variance, sampling, likelihood, confidence intervals, hypothesis tests, bootstrap, permutation tests, Bayesian credible intervals, missing-data mechanisms.

Bayes:
P(H|D) = P(D|H)P(H) / P(D).

Expected value:
E[X] = Σ x p(x) for discrete X; E[X] = ∫ x f(x) dx for continuous X.

Variance:
Var(X) = E[(X-E[X])²].

Distinguish a probability of data conditional on a hypothesis from the probability that the hypothesis is true. A small p-value does not measure effect size or practical importance.

## 3. Information theory and signal detection
Required topics: entropy, cross-entropy, KL divergence, mutual information, channel capacity, redundancy, coding, error detection/correction, ROC and precision-recall analysis.

Entropy:
H(X) = -Σₓ p(x) log₂ p(x).

Mutual information:
I(X;Y) = Σₓ,ᵧ p(x,y) log [p(x,y)/(p(x)p(y))].

Use these concepts for payload capacity, information preservation, feature dependence, and representation learning. Mutual information estimates can be biased in finite samples; state the estimator and assumptions.

For marker decoding report:
- bit error rate (BER) = erroneous recovered bits / transmitted bits;
- exact-message recovery rate;
- detection precision, recall, false-positive rate, and false-negative rate;
- ROC-AUC and PR-AUC when thresholds matter;
- detection performance under each transformation;
- decoder confidence calibration.
Do not report only accuracy when positives are rare.

## 4. Digital signal processing
Required topics: sampling, quantization, aliasing, Nyquist-Shannon sampling theorem, Fourier transform, frequency-domain filtering, time-frequency analysis, windowing, spectral leakage, compression artifacts, synchronization, error-correcting codes.

For audio sampled at rate fₛ, the Nyquist frequency is fₛ/2; frequencies above it must be filtered before downsampling to prevent aliasing. For video, frame sampling can miss short-lived objects or text; record sampling policy and compare fixed-interval sampling with scene-change sampling.

Treat a platform transcode as a lossy/noisy channel. Measure what survives; do not infer preservation from source metadata alone.

## 5. Optimization and machine learning
Required topics: empirical risk minimization, loss functions, gradient descent, SGD/AdamW, regularization, bias-variance trade-off, overfitting, early stopping, calibration, class imbalance, uncertainty, ablation, hyperparameter search.

Common losses:
- Binary cross-entropy: -[y log(p) + (1-y)log(1-p)].
- Multiclass cross-entropy: -Σᵢ yᵢ log(pᵢ).
- Pairwise ranking loss: penalize a positive item scored below a negative item.
- Listwise ranking losses: optimize a distribution or permutation over candidate lists.

Always define the target. A model that predicts labels from a benchmark does not prove those labels are the ones used by Instagram.

## 6. Recommender-system evaluation
Classification metrics: precision, recall, F1, ROC-AUC, PR-AUC, log loss, Brier score, calibration error.
Retrieval metrics: Recall@K, Precision@K, HitRate@K, MRR@K, candidate coverage.
Ranking metrics: NDCG@K, MAP@K, MRR@K, pairwise accuracy.
System/user metrics: latency, throughput, diversity, novelty, freshness, exposure concentration, retention and satisfaction proxies.

For binary relevance at rank r:
DCG@K = Σᵣ₌₁ᴷ (2^relᵣ - 1) / log₂(r+1).
NDCG@K = DCG@K / IDCG@K.

Use time-based, group-aware, or user/item-disjoint splits according to the deployment question. Random row splits can leak user, item, or future information. Never tune on the final test set.

## 7. Causal inference
Required topics: potential outcomes, DAGs, confounding, selection bias, mediation, interference, consistency, positivity, exchangeability, randomization, blocking, matching, difference-in-means, difference-in-differences, regression adjustment, sensitivity and robustness checks.

Average treatment effect:
ATE = E[Y(1)-Y(0)].

In practice, Y(1) and Y(0) are not both observed for the same unit. The design and assumptions justify an estimator; code cannot repair an unidentified causal question.

## 8. Power and sample size
For a simple equal-sized two-arm comparison of means with independent observations, an approximate per-arm sample size is:

n ≈ 2 (z₁₋α/₂ + z₁₋β)² σ² / δ²

where α is the type-I error rate, 1-β is power, σ is the assumed standard deviation, and δ is the smallest effect worth detecting. This approximation is not suitable without adjustment for clustering, repeated measures, unequal allocation, non-normal outcomes, attrition, or multiple testing.

Estimate variance and baseline rates from pilot data or a defensible historical source. State the minimum detectable effect before observing the result. Do not select sample size after seeing which result looks favourable.

## 9. Measurement quality and reproducibility
- Define every metric, numerator, denominator, time window, and missing-value rule.
- Separate statistical significance from practical significance.
- Show effect sizes and confidence intervals, not p-values alone.
- Use bootstrap or randomization inference when assumptions justify it.
- Correct for multiple comparisons (e.g., Holm or a predeclared false-discovery-rate procedure).
- Keep one primary outcome per confirmatory experiment; label exploratory outcomes.
- Report every planned experiment, including null and negative results.
- Log model/checkpoint, tool version, hardware, config, seed, data hash, and code commit.

## Learning sequence
1. Linear algebra, probability, and calculus needed for gradient-based models.
2. Statistical inference and experimental design.
3. Signal processing and information theory for media markers.
4. Optimization and deep learning.
5. Retrieval/ranking metrics and causal inference.
6. Robustness, calibration, uncertainty, and reproducibility.

Prefer original textbooks, university lecture notes, peer-reviewed methods papers, and official library documentation. Do not treat an LLM summary as a mathematical proof.
