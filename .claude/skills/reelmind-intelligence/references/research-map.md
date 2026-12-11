# REELMIND Research Map

## Core question
Which observable properties of a short-form video and its publication context can be associated with content understanding, eligibility, retrieval, ranking, and audience response—and which of those relationships can be tested reliably?

## Workstream A — Platform disclosures
Study Instagram Reels separately from Feed, Explore, Stories, and Facebook Reels. Extract only claims directly supported by Meta's public system cards, transparency pages, engineering posts, and official documentation.

## Workstream B — Recommendation architecture
Build a conceptual map of:
- Candidate sourcing and retrieval.
- Eligibility and integrity filters.
- Early-stage and late-stage ranking.
- User/item representations and embeddings.
- Predicted actions and multi-objective scoring.
- Feedback loops and personalization.
- Diversity, freshness, and satisfaction constraints.

Do not assume every surface uses the same architecture or features.

## Workstream C — Content understanding
Study text, image, video, audio, speech, OCR, semantic embeddings, temporal patterns, and multimodal fusion. Identify what can be measured locally from a source file versus what is known to be extracted by Instagram.

## Workstream D — Media pipeline
Create reproducible inspection and transformation tools for file metadata, frame sampling, OCR, audio extraction, captions/subtitles, and transcoding. Record whether each signal survives export, upload, and platform processing; do not assume it does.

## Workstream E — Marker hypotheses
Treat each proposed marker channel as a separate hypothesis:
- Visible on-screen text.
- Captions and hashtags.
- Spoken words and audio.
- Subtitle tracks.
- Container/file metadata.
- Pixel-level or steganographic signals.
- Any proposed machine-readable payload.

For each channel ask: Is it present? Is it preserved? Is it detectable? Is there evidence the platform uses it? Does it produce a measurable effect? These are separate questions.

## Workstream F — Experiments
Use matched baseline/treatment designs, repeated trials, predefined metrics, and careful control of account history, content quality, topic, audio, posting time, audience, and platform changes.

## Expected deliverables
- Source register with claim-level notes.
- Technical reference documents.
- Media inspection toolkit.
- Experiment protocols and raw-data schemas.
- Analysis reports including null findings.
