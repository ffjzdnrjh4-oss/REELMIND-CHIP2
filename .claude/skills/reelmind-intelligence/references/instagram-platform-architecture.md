# Instagram Recommendation Architecture — Primary-Source Handbook

Research snapshot: 2026-12-11. This is a public-evidence map, not a claim to know Meta's proprietary production implementation.

## Evidence rules

- **Verified disclosure**: explicitly stated by Meta/Instagram in the cited source.
- **Research result**: reported in a paper; scope is limited to its platform, surface, data, and evaluation.
- **Engineering inference**: a reasonable system-level interpretation, not an Instagram fact.
- **Unknown**: not publicly established.
- Never treat Feed, Explore, Instagram Reels, Stories, Facebook Reels, and ads as interchangeable.

## 1. The system is not one universal algorithm

Meta describes many AI systems operating separately and sometimes together. Each system may contain multiple models for identifying content and predicting interest. Instagram's public system-card family includes Feed, Feed Recommendations, Stories, Explore, Reels Chaining, Search, Suggested Accounts, and Notifications. This means the correct unit of analysis is a **surface + task + model stage**, not “the Instagram algorithm” as one object.

Sources:
- Meta, “Introducing 22 system cards…”, 2023-06-29: https://ai.meta.com/blog/how-ai-powers-experiences-facebook-instagram-system-cards/
- Meta system cards index: https://ai.meta.com/tools/system-cards/
- Meta, “Journey to 1000 models…”, 2025-05-21: https://engineering.fb.com/2025/05/21/production-engineering/journey-to-1000-models-scaling-instagrams-recommendation-system/

## 2. Publicly described ranking funnel

Meta's 2025 Instagram engineering article describes a general per-surface funnel:
1. sourcing / retrieval,
2. early-stage ranking (ESR),
3. late-stage ranking (LSR).

The Explore engineering article gives a more detailed Explore-specific sequence:
1. retrieval from multiple candidate sources,
2. first-stage ranking,
3. second-stage ranking,
4. final reranking.

The Explore article describes retrieval sources including real-time sources, pre-generated sources, heuristic/trending sources, and ML-based sources. It describes Two-Tower models that separately encode user and media/author features into embeddings; approximate nearest-neighbour search can retrieve candidates near a user embedding. It also describes a lightweight first ranker and a heavier second ranker, with reranking for integrity and diversity.

**Boundary:** the detailed four-stage pipeline is an Explore disclosure. Do not assert that every Reels request uses precisely the same stages, models, candidate counts, or ordering.

Sources:
- Meta Engineering, “Scaling the Instagram Explore recommendations system”, 2023-08-09: https://engineering.fb.com/2023/08/09/ml-applications/scaling-instagram-explore-recommendations-system/
- Meta Engineering, “Journey to 1000 models…”, 2025-05-21: https://engineering.fb.com/2025/05/21/production-engineering/journey-to-1000-models-scaling-instagrams-recommendation-system/

## 3. Content understanding and multimodal analysis

Meta's 2023 explanation of unconnected recommendations describes production content-understanding capabilities including:
- visual recognition and object detection,
- text extraction,
- audio recognition,
- topic/genre classification,
- hashtag prediction,
- similarity matching and clustering.

It names research families such as MViT, XLM-R/XLM-V, FLAVA and Omnivore as part of the research foundation. The disclosure says these capabilities support content understanding and integrity/recommendation-guideline enforcement.

**What this establishes:** Meta publicly describes multimodal content-understanding systems in its recommendation ecosystem.
**What it does not establish:** the exact model, feature schema, thresholds, or weighting used for a particular Instagram Reel; whether every uploaded frame/audio/text track is processed; or whether arbitrary hidden payloads are interpreted as instructions.

Source:
- Meta AI, “The AI behind unconnected content recommendations on Facebook and Instagram”, 2023-06-29: https://ai.meta.com/blog/ai-unconnected-content-recommendations-facebook-instagram/

## 4. User preference, feedback, and cold start

The same Meta disclosure describes:
- implicit feedback such as watching a video fully, liking, or leaving after a few seconds;
- explicit feedback such as Show More / Show Less;
- preference refinement after recommendations;
- cold-start systems including few-shot learning / Meta Interest Learner and online learning intended to give new high-quality content a chance to find a relevant audience.

Meta's 2026 Facebook Reels article describes a User True Interest Survey (UTIS) model that supplements behavioural signals with direct survey feedback about interest match. It reports that audio, production style, mood, and motivation may matter to perceived relevance in that Facebook Reels study. This is a useful hypothesis source for content annotation, but it is **Facebook Reels**, not proof of the Instagram Reels implementation.

Sources:
- https://ai.meta.com/blog/ai-unconnected-content-recommendations-facebook-instagram/
- https://engineering.fb.com/2026/01/14/ml-applications/adapting-the-facebook-reels-recsys-ai-model-based-on-user-feedback/

## 5. Instagram Feed card — use narrowly

The Instagram Feed system card describes a sequence involving candidate sourcing, filtering, prediction of actions, score combination, integrity demotions, and diversity rules. It mentions predictions such as comments, likes, saves, profile taps, and video watching.

This card is Feed-specific and dated 2022-02-23. It is not a current, complete Reels technical specification.

Source:
- https://ai.meta.com/tools/system-cards/instagram-feed-ranking/

## 6. What can be inferred for REELMIND

Reasonable engineering model (not a disclosed complete Reels architecture):
- Content representations may be produced from visual, audio, and textual evidence.
- Candidate retrieval and ranking are distinct problems.
- User-interest representations and creator/content representations may interact.
- Ranking optimizes multiple predicted outcomes and may include integrity, quality, diversity, and long-term satisfaction constraints.
- User feedback can update preference estimates.
- A creator-side signal can only matter if it is ingested, represented, and used in a relevant task; local detectability alone is insufficient.

## 7. Hidden-marker evidence ladder

For each proposed channel, test these gates independently:
1. **Encode** — does the marker exist in the source asset?
2. **Survive** — does it remain after export, upload, and platform transcoding?
3. **Detect** — can an independent decoder/OCR/ASR recover it?
4. **Platform ingest** — is there evidence Instagram extracts this exact channel?
5. **Model use** — is there evidence that the extracted feature enters a relevant recommendation model?
6. **Causal effect** — does randomized testing show a repeatable distribution or audience effect?
7. **Control** — does changing only the marker reliably and predictably change the intended outcome?

Passing gates 1–3 does not establish gates 4–7.

## 8. High-priority unknowns

- Exact Instagram Reels candidate sources and their current weights.
- Exact Reels ranking objectives, model features, and per-stage architecture.
- Whether OCR/ASR is applied to every Reel, at what sampling rate, and with what retention.
- Whether container metadata, subtitle streams, steganographic patterns, or non-visible text are extracted and used for recommendation.
- Whether creator-side metadata affects semantic classification, retrieval, eligibility, ranking, or none of these.
- How distribution differs by geography, language, account state, surface, and experiment cohort.

## 9. Required citation discipline

For every claim in project docs, record the source URL, publisher, publication/update date, surface, direct supporting passage, evidence label, and limitation. If a Meta source is old, label it historical disclosure and seek a newer corroborating source. Never convert an architecture disclosure for Explore or Facebook Reels into a claim about Instagram Reels.
