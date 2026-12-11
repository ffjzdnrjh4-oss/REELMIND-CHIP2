# REELMIND CHIP — System Architecture and Evidence Gates

## Product definition
REELMIND CHIP is a research and engineering program for machine-readable structured media signals. The intended product direction is to encode a compact description of relevant video attributes into one or more media channels and test whether the signal can be decoded after processing and whether recommendation platforms use it.

The project is not yet a demonstrated Instagram algorithm-control technology. The engineering system must be useful even if hidden-payload hypotheses fail: a validated media-analysis and signal-testing platform is still a meaningful output.

## Architecture layers

### L0 — Research and evidence base
Inputs: official Meta/Instagram disclosures, system cards, research papers, standards, source-code repositories, tool documentation, user-provided PDFs.
Outputs: claim-level source register, paper reviews, hypothesis register, version/date audit.
Rule: a paper about another platform or surface can inform a design hypothesis but cannot establish Instagram implementation.

### L1 — Asset intake and provenance
Inputs: authorized source videos, audio, captions, subtitles, metadata, permitted analytics exports.
Outputs: immutable original, cryptographic hash, manifest, consent/data-rights notes, processing environment.
No raw personal media or account exports should be committed to a public repository without explicit rights and sanitization.

### L2 — Multimodal feature extraction
Extract technical properties, frames, scenes, OCR, ASR, audio features, subtitle/caption text, semantic labels, embeddings, temporal alignment.
Outputs: structured feature record with timestamps, confidence, model/tool version, config, provenance.
Local model output is a description of the asset, not a copy of Instagram's private feature vector.

### L3 — Marker design and encoding
For each candidate channel define:
- payload schema and version;
- encoding method and location;
- capacity and expected bit/error rate;
- perceptual visibility/audibility;
- decoder and error-correction strategy;
- robustness assumptions;
- false-positive / false-negative costs;
- platform policy, copyright, accessibility, and user-experience review.

Candidate channels to evaluate independently:
1. Visible text and graphic overlays readable by OCR.
2. Captions, hashtags, and metadata supplied as post text.
3. Spoken language and audio.
4. Subtitle tracks and burned-in captions.
5. Pixel-level or frequency-domain signals.
6. Container/file metadata.
7. Any proposed non-visible or steganographic payload.

Do not assume a channel survives or is read by the platform. Avoid deceptive payloads that misrepresent video content or impair viewer experience.

### L4 — Local decoder and signal verification
Tests: exact payload recovery; bit error rate; synchronization; false detection; detection threshold; robustness under transformations; quality/perceptual impact; inter-device/inter-decoder reproducibility.
Controls: no payload, sham payload, known positive reference, random or permuted payload, human-readable baseline.
Output: local signal reliability report.

### L5 — Surrogate ML and recommender sandbox
A local, transparent model may be used to test whether features are predictive of labelled topics or simulated user preferences. Candidate components:
- multimodal encoder;
- content taxonomy/classifier;
- two-tower retrieval baseline;
- approximate nearest-neighbour index;
- ranker and listwise re-ranker;
- calibration and diversity evaluation.

A local surrogate is a scientific instrument, not a replica of Instagram. It can show that features carry information in the surrogate task; it cannot establish the same effect on Instagram.

### L6 — Platform-facing observation
Use only public disclosures, official APIs/exports, authorized account insights, and permitted posting/testing.
Measure the observable outcome separately from hidden mechanism:
- reach and impressions;
- non-follower reach;
- watch time and completion;
- saves, shares, follows, profile visits;
- aggregate audience composition where available.
Do not treat any one metric as a direct readout of internal retrieval or ranking.

### L7 — Causal experiment and inference
Pre-register treatment, controls, outcomes, sample-size rationale, exclusions, time window, and analysis. Control account, creator, topic, editing, audio, publication window, audience, and platform changes to the extent feasible.

### L8 — Release, audit, and governance
Version source, code, model weights, configs, datasets, experiment records, and licenses. Run tests, security scans, reproducibility checks, and independent review before accepting a milestone.

## Evidence gates

| Gate | Question | Passing evidence | Does not prove |
|---|---|---|---|
| G0 — Defined | Is the hypothesis falsifiable? | Written payload/channel, mechanism, outcome, controls, falsification criterion | Feasibility |
| G1 — Encoded | Is it present in original media? | Independent encoder/decoder test, payload manifest, bit-level proof | Survival |
| G2 — Robust | Does it survive relevant transformations? | Predefined transcode/crop/resize/recompress tests, BER and detection curves | Platform reading |
| G3 — Platform ingestion | Does the platform access/extract the representation? | Direct technical evidence or an unusually strong independently replicated platform-behaviour test that isolates the channel | Ranking effect |
| G4 — Decision relevance | Does it affect classification, eligibility, retrieval, or ranking? | Causal evidence under preregistered design, with alternative explanations assessed | General control |
| G5 — Repeatability | Is the effect stable across time/accounts/content? | Independent replication, effect-size intervals, bounded operating conditions | Universal guarantee |

The existing H0–H5 marker ladder and these G0–G5 project gates should be kept aligned; if terminology changes, update both documents together.

## Product milestones
1. Reliable media intake and multimodal feature report.
2. Reproducible marker encoder/decoder bench across multiple channels.
3. Locally validated signal robustness and detection curves.
4. Local semantic/recommender surrogate with honest baselines.
5. Preregistered platform-observation study using permitted analytics.
6. Only if the evidence allows it: a bounded claim about a specific platform effect.
