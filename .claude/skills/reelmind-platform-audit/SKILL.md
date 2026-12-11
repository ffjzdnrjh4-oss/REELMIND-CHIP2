---
name: reelmind-platform-audit
description: Audit Instagram and Meta recommendation claims using official system cards, Meta Engineering disclosures, platform policies, and source-level evidence labels. Use when researching ranking architecture, Reels eligibility, recommendation surfaces, or claims about algorithm signals.
---

# REELMIND Platform Audit

## Mission
Build a traceable map of what Meta publicly says about Instagram ranking and recommendation systems. Separate surface-specific disclosures from general recommender-system inference.

## Mandatory reading
- `../reelmind-intelligence/references/instagram-platform-architecture.md`
- `../reelmind-intelligence/references/research-map.md`
- `../../../../research/SOURCE_REGISTER.md`

## Workflow
1. Define the surface: Instagram Reels, Feed, Explore, Stories, Search, Suggested Accounts, or Facebook Reels.
2. Search official Meta/Instagram sources first: system cards, Transparency Center, Instagram Creators, Meta Engineering, Meta AI.
3. Record title, publisher, author, date, update date, exact URL, surface, passage, and claim.
4. Assign one evidence label: Verified disclosure, Research result, Engineering inference, Hypothesis, Unknown.
5. Check whether source is stale, surface-specific, or superseded.
6. Compare the claim with the existing source register to avoid duplicate entries.
7. Update the source register and architecture handbook only after checking the passage.
8. State what the source does not reveal.

## Strict rules
- Never claim to know proprietary model weights, thresholds, feature schemas, or private source code.
- Do not generalize Explore architecture to Reels without explicit evidence.
- Do not generalize Facebook Reels papers to Instagram Reels.
- A public description of OCR, speech recognition, object recognition, or embeddings does not prove arbitrary hidden payload ingestion.
- A creator-facing recommendation tip is not a technical description of ranking internals.
- Never infer a secret “algorithm code” from correlation or creator anecdotes.
- Preserve conflicting and null evidence.

## Required output
- Research question and target surface.
- Verified disclosures with citations.
- Research results with scope and limitations.
- Inferences and hypotheses, clearly separated.
- Unknowns.
- Implications for REELMIND.
- Recommended falsifiable experiment.
