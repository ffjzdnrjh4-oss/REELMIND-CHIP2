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


## Uploaded-paper knowledge base

The first user-provided research batch has been reviewed and indexed:
- `references/uploaded-paper-review.md` — paper-by-paper synthesis of nine unique studies, cross-paper model, signal taxonomy, limitations, and implementation priorities.
- `references/marker-signal-evidence.md` — evidence ladder and falsification requirements for visible, textual, audiovisual, metadata, and hidden-payload hypotheses.
- `research/SOURCE_REGISTER.md` — bibliographic register and duplicate handling.

Start with the uploaded-paper review before designing new experiments. The review is a synthesis of the supplied PDFs; it does not certify every paper's external publication status. In particular, independently verify the bibliographic status and methods of the multimodal foundation-model paper before treating it as high-confidence evidence.


## Uploaded-paper knowledge base — batch 2

- references/uploaded-paper-review-batch-2.md — detailed review of SilverTorch (UP-010), GAMER (UP-011) and TGR (UP-012), including comparisons with batch 1.
- LIGE-GR (arXiv:2609.18148v2) was re-uploaded and remains UP-003; do not count twice.
- Combined corpus: 12 unique works. Batch 2 adds retrieval-serving infrastructure (SilverTorch), behavior-depth sequence modelling (GAMER) and an integrated generative ranking/reasoning stack (TGR).



## Official Instagram / Meta architecture corpus
Read `references/instagram-platform-architecture.md` for claim-level synthesis of Meta disclosures. Key sources include the Meta system-card family (2023), unconnected recommendations explanation (2023), Instagram Explore architecture (2023), Instagram's 1000-model infrastructure article (2025), and adjacent Facebook Reels UTIS work (2026). Preserve surface distinctions: Explore-specific and Facebook Reels disclosures are not automatically Instagram Reels facts.

## Multimodal signal measurement
Read `references/multimodal-signal-taxonomy.md` for local measurement families: technical/container, visual, OCR, audio/ASR, subtitles, semantic, temporal/narrative, and publication context. Local extraction is not evidence of platform ingestion or ranking use.

## Controlled research program
Read `references/experiment-program.md` before testing any marker or content signal. It separates asset encoding, signal survival, detection, platform ingestion, model use, causal effect, and controllability. Null and negative results are required outputs.

## New Claude Code skills
- `.claude/skills/reelmind-platform-audit/SKILL.md` — official-source audit and evidence discipline.
- `.claude/skills/reelmind-media-lab/SKILL.md` — reproducible local video analysis and tool review.
