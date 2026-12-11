# REELMIND Experimental Program

Version: 1.0 — 2026-12-11

## Goal

Determine whether controllable video properties are associated with content interpretation or audience distribution, and separately test the hidden-marker hypothesis. Do not optimize for platform manipulation, policy evasion, fake engagement, or guaranteed reach.

## Causal chain to test

Asset feature → survives processing → platform extracts feature → feature influences content representation/retrieval/eligibility/ranking → audience exposure → audience response.

Every arrow is a separate empirical question. Public Meta disclosures establish that multimodal content understanding exists in the broader ecosystem; they do not establish the complete chain for a particular marker in Instagram Reels.

## Experiment families

### E0 — Measurement reliability
- Repeatedly analyze the same assets with pinned tools.
- Establish OCR/ASR/scene detection error rates using human-labeled ground truth.
- Check inter-annotator agreement for topic, intent, mood, production style, and audience concepts.
- Output: reproducibility report and annotation handbook.

### E1 — Signal survival
- Create matched source/export variants with one technical property changed at a time.
- Compare source and post-processing files where access is authorized.
- Measure metadata survival, OCR readability, audio/transcript integrity, frame changes, subtitle stream survival.
- This only establishes technical survival, not platform ingestion.

### E2 — Semantic consistency
- Have independent human annotators label content topic, intent, entities, audience concepts, mood, and narrative.
- Compare labels with local model outputs.
- Test whether semantic labels remain stable under benign transformations (compression, crop, minor audio level change).
- Do not claim Instagram uses the local model's labels.

### E3 — Visible text / caption / spoken-language variants
- Use matched creative assets with one channel changed at a time: on-screen text, caption, spoken wording, or hashtags.
- Keep topic, length, creator, audio, editing, posting conditions, and call-to-action as constant as possible.
- Evaluate whether observed outcomes differ, while acknowledging organic distribution noise and platform changes.

### E4 — Hidden payload / non-visible marker
- Pre-register exact encoding, payload channel, expected decoder, and predicted outcome.
- Include a true no-payload control, sham payload, and payload variants.
- Verify bit-level presence and post-transcode survival independently.
- Test whether the signal is detectable by a specified local detector.
- Do not infer platform detection from local decoding.
- A causal ranking claim requires independent replication and evidence that the platform could access the signal. If access/ingestion cannot be established, classify the result as unexplained association, not proof.

### E5 — Audience outcome and distribution
- Use only authorized account insights and platform-provided metrics.
- Separate impressions/reach, non-follower reach, average watch time, completion, replays, saves, shares, profile visits, follows, and audience geography/demographics when available.
- Define a primary outcome before the test. Avoid choosing the best-looking metric after seeing results.
- Use repeated matched tests, account-level blocking where feasible, and a pre-defined observation window.

## Design principles

- Pre-register hypothesis, treatment, controls, primary outcome, exclusion criteria, sample size logic, and analysis before publishing.
- Randomize assignment where possible; if randomization is impossible, state the limits and use matched pairs / interrupted time series cautiously.
- Avoid posting identical duplicate content in ways that violate platform rules; use original matched creative variants.
- Hold one variable constant/change one variable where practical.
- Record account age/history, follower count, posting cadence, prior audience, topic, audio rights/trending status, posting time, region/language, collaboration tags, paid promotion, moderation/eligibility status, and contemporaneous platform changes.
- Do not compare raw view counts across unrelated accounts or dates as causal evidence.
- Use confidence intervals/effect sizes, not only p-values. Correct for multiple comparisons.
- Report null, negative, and ambiguous results.
- Replicate on another time block and, where possible, another eligible account.
- Respect Instagram terms, privacy, copyright, and rate limits. No bot engagement, private scraping, credential sharing, or artificial traffic.

## Metrics dictionary

| Metric | Meaning | Caution |
|---|---|---|
| Reach | Unique accounts reached | Not identical to impressions |
| Impressions/plays | Exposure/play count as defined by Insights | Definitions may change |
| Non-follower reach | Exposure outside current follower base | Useful discovery proxy, not proof of recommendation source |
| Average watch time | Mean watched duration | Confounded by clip length and replay accounting |
| Completion rate | Fraction meeting a defined completion criterion | Define numerator/denominator precisely |
| Shares/sends | Sharing behaviour | May be private and not fully observable |
| Saves | Explicit save action | Does not reveal why saved |
| Follows/profile visits | Downstream conversion | May lag exposure |
| Audience composition | Available aggregate audience breakdown | May be suppressed or sampled |

## Stop / interpretation rules

- If a marker does not survive upload/transcoding, stop claims about downstream interpretation for that channel.
- If survival is confirmed but platform extraction is unknown, label platform interpretation **Unknown**.
- If outcomes differ but treatments were not randomized or confounds remain, label **Observed association**.
- If a randomized test shows a repeatable effect, it supports an effect of the treatment package under those conditions, not necessarily the proposed mechanism.
- Claim a hidden-marker mechanism only with direct evidence of extraction/feature use plus repeatable causal results.
