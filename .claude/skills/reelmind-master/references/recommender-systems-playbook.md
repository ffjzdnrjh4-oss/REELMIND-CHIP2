# Recommender Systems Engineering Playbook

## Purpose
Build a scientifically honest local understanding of recommendation systems and a sandbox for testing feature hypotheses. This playbook does not claim to reproduce Instagram's private stack.

## 1. Typical conceptual pipeline
A large recommender may contain several distinct functions. The exact implementation varies by platform and product surface.

1. **Content understanding:** extract item attributes, text, visual/audio features, topics, and embeddings.
2. **Eligibility and integrity:** determine whether content can be recommended under policy, quality, safety, and product-specific rules.
3. **Candidate generation/retrieval:** identify a manageable set of potentially relevant items from a large corpus.
4. **Early ranking:** cheaply remove weak candidates using lightweight features/models.
5. **Late ranking:** use richer features and multi-task predictions to score remaining candidates.
6. **Re-ranking:** account for diversity, freshness, repetition, integrity, and product constraints.
7. **Feedback:** user behaviour and explicit feedback update the user representation and model/system state.

This is a conceptual decomposition. Do not assert a stage exists in Instagram Reels in a particular form unless an official disclosure or paper establishes it for that surface.

## 2. Retrieval and representation
Study:
- content/user/item embeddings and two-tower models;
- approximate nearest-neighbour (ANN) indexing;
- collaborative filtering and factorization;
- graph-based retrieval;
- sequence/session recommendation;
- multi-interest user profiles;
- freshness, exploration, and cold-start retrieval.

For a two-tower baseline, encode a user/context u and candidate item v into vectors f(u) and g(v), then score by dot product or cosine similarity. Train and evaluate negative sampling, temporal splits, candidate coverage, and ANN recall. Do not assume creator-supplied metadata is consumed by the real platform.

## 3. Ranking
Study pointwise, pairwise, and listwise objectives; logistic regression and gradient-boosted trees as baselines; neural multi-task ranking; calibrated prediction; position bias; exposure bias; delayed feedback; and slate-level constraints.

A local ranker should have:
- explicit labels and label-generation rules;
- user and item feature provenance;
- train/validation/test split by time and/or user;
- baseline model;
- ablations for each feature family;
- feature leakage checks;
- offline ranking metrics;
- calibration and subgroup analysis;
- latency/resource budget where relevant.

## 4. Multi-objective relevance
Watch time alone is an imperfect objective. It can be confounded by video duration, autoplay, replay, position, and user intent. Measure several outcomes independently and avoid optimising for harmful or deceptive engagement.

Potential objectives include explicit satisfaction, topic relevance, completion, return intent, negative feedback, diversity, and long-term value. Each needs a defensible label and measurement method.

## 5. Multimodal content representation
Study separate encoders for frame sequences, OCR text, audio/speech, caption text, and metadata. Compare:
- early fusion (combine features before the predictor);
- late fusion (combine calibrated model outputs);
- cross-modal alignment/attention;
- missing-modality and low-confidence handling;
- temporal aggregation and scene-level representations.

A model trained on public data is a surrogate. Its embeddings and labels are not Instagram's internal representation.

## 6. Candidate local model ladder
Start simple and add complexity only when it answers a defined question:
1. Rule-based content taxonomy and interpretable baseline.
2. TF-IDF / logistic regression for text labels.
3. Pretrained frame/text embeddings + linear/GBDT model.
4. Two-tower retrieval baseline with ANN.
5. Sequence-aware model when sufficient sequential data exists.
6. Multimodal fusion and listwise ranking only when baseline limitations justify them.

Do not train a large model before confirming data quality, task labels, baseline performance, and a meaningful evaluation split.

## 7. Evaluation and datasets
Use the metric definitions in `mathematics-and-measurement.md`. Evaluate retrieval and ranking separately. Report confidence intervals and bootstrap over the correct independent unit (e.g., user, session, creator, or post), not blindly over correlated rows.

Before using a dataset, verify its source, terms, consent/collection basis, fields, missingness, time range, population, and whether it represents the intended product. A research dataset from another short-video platform can test methods, not prove Instagram's implementation.

## 8. Repositories to study, not install by default
- Meta PyTorch TorchRec: production-scale recommendation primitives, embeddings and sharding; BSD-3-Clause.
- NVIDIA Merlin Transformers4Rec: sequential/session recommendation with PyTorch; Apache-2.0.
- FAISS: vector similarity search and ANN experiments; verify the current release/license and target hardware before pinning.
- RecBole and Microsoft Recommenders: broad research baselines and tutorials; audit current maintenance, dependency compatibility, and each repository's license before adoption.

The project's trusted-resource registry records current candidate status. Never add frameworks just to make the stack look advanced.
