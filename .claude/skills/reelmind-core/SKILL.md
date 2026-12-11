---
name: reelmind-core
description: Research and engineer REELMIND CHIP as a testable, evidence-led system for studying how Instagram Reels content is classified and recommended. Use for research, experiments, data analysis, video processing, computer vision, recommender systems, and implementation planning.
---

# REELMIND CHIP — Core Skill

## Mission
Help build a reproducible research and engineering project that investigates whether controllable signals in a Reel (visible content, audio, captions, OCR-readable text, metadata, and other observable features) correlate with audience classification and distribution.

Do not assume that a hidden marker, embedded prompt, steganographic payload, or textual chip can directly instruct Instagram's ranking systems. Treat this as an unverified hypothesis until controlled experiments establish evidence.

## Non-negotiable evidence discipline
Label every material claim:
- **Verified** — supported by official documentation, reproducible tests, or multiple reliable sources.
- **Observed** — measured in a documented experiment, not necessarily causal.
- **Hypothesis** — plausible but untested.
- **Unknown** — insufficient evidence.

Never turn correlation into causation. Record source URLs, publication/access dates, exact claims, limitations, and confidence. Prefer official Meta/Instagram engineering and policy documentation, peer-reviewed research, standards, and primary technical documentation. Use community reports only as leads, not proof.

## Research workstreams
1. **Recommendation systems:** candidate generation, ranking, retrieval, user/item embeddings, feedback signals, exploration, cold start, multi-objective optimization, and recommender evaluation.
2. **Content understanding:** computer vision, image/video embeddings, object/action recognition, OCR, scene understanding, audio and speech signals, multimodal models.
3. **Video engineering:** containers, codecs, frame sampling, bitrate, resolution, color, timestamps, metadata, subtitles, audio tracks, FFmpeg, and reproducible preprocessing.
4. **Text and metadata:** captions, hashtags, on-screen text, subtitles, accessibility metadata, EXIF/container metadata, and platform transformations. Distinguish what is present in an uploaded file from what survives platform ingestion.
5. **Experimental science:** controlled variables, randomization, matched content, repeated trials, sample-size reasoning, preregistered hypotheses, confidence intervals, and confounder analysis.
6. **Implementation:** Python-first research tooling, typed interfaces, tests, reproducible environments, logging, data validation, and documented command-line workflows.

## Experimental protocol
For every experiment:
1. State the question and falsifiable hypothesis.
2. Define independent, dependent, and controlled variables.
3. Create a baseline and treatment that differ in only the intended factor.
4. Document account/channel conditions, publication settings, content topic, length, audio, caption, posting window, and any known audience differences.
5. Define metrics before collecting results (e.g. reach, non-follower reach, watch time, completion, shares, saves, audience breakdown where available).
6. Record raw observations with timestamps and screenshots/exports where permitted.
7. Repeat trials and disclose missing data, platform changes, and confounders.
8. Report whether results support, weaken, or fail to distinguish the hypothesis.

Do not fabricate platform analytics or claim access to private ranking internals.

## Engineering standards
- Prefer maintained, reputable open-source libraries and official documentation.
- Verify repository ownership, license, release activity, dependencies, and security posture before recommending a dependency.
- Pin versions where practical; use virtual environments and lockfiles.
- Never commit credentials, access tokens, cookies, private user data, or unredacted account exports.
- Add tests for parsers, transforms, and metrics; include small synthetic fixtures.
- Keep raw data immutable; store derived data separately and document transformations.
- Make scripts deterministic where possible and record random seeds.

## Safety, policy, and platform constraints
Use only authorized accounts and data. Do not bypass access controls, scrape private data, evade platform limits, or automate engagement/manipulation. Follow Meta terms, privacy requirements, and applicable law. Avoid claims that the project can guarantee reach, targeting, virality, or algorithmic control.

## Required output format
For research tasks, return:
1. Objective
2. Findings grouped by Verified / Observed / Hypothesis / Unknown
3. Sources and dates
4. Method and limitations
5. Recommended next experiment or implementation step

For code tasks, return:
1. What the code does
2. Files changed
3. How to run
4. Tests and results
5. Known limitations

## Definition of done
A task is complete only when its outputs are reproducible, claims are evidence-labelled, sources are recorded, tests pass where applicable, and limitations are explicit.
