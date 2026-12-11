# Marker Hypotheses — Evidence and Falsification

This document is a guardrail against confusing a measurable media feature with a proven platform ranking signal.

## Hypothesis ladder

A proposed marker can only advance through the following evidence ladder:

- **H0 — Encoded:** the marker is inserted into the source asset.
- **H1 — Survives:** it remains present after export and platform upload/transcoding.
- **H2 — Decodable:** a defined decoder can recover it from the platform-processed asset.
- **H3 — Platform-readable:** independent evidence shows the platform's systems actually extract or ingest this representation.
- **H4 — Ranking-relevant:** a controlled experiment demonstrates that the extracted signal affects retrieval, eligibility, or ranking.
- **H5 — Controllable and repeatable:** repeated tests establish a predictable effect under defined conditions.

H0-H2 are local engineering questions. H3-H5 require evidence about platform behaviour and cannot be inferred from local file inspection.

## Channel-by-channel status from the uploaded papers

| Channel | Evidence in uploaded papers | Current project status |
|---|---|---|
| Visual frames and scenes | P1 measures visual features; P7 proposes visual representation; P9 describes VLM video understanding in a platform system | Locally measurable; platform-specific Instagram use remains unknown |
| Audio and speech | P1 extracts audio properties; P7 proposes audio fusion | Locally measurable; Instagram feature usage remains unknown |
| Captions/titles/text semantics | P7, P8 and P9 describe semantic text or video understanding in other/platform-side pipelines | Plausible content representation; exact Instagram ingestion and weights unknown |
| On-screen text/OCR | P1 and P9 motivate multimodal analysis; supplied papers do not prove arbitrary OCR text is a controllable ranking instruction | Test OCR visibility and persistence separately; no control claim |
| Container/file metadata | No supplied paper demonstrates creator-side container metadata as an Instagram ranking instruction | Unproven; first establish whether metadata survives upload |
| Steganographic or hidden payload | No supplied paper demonstrates this mechanism for Instagram recommendation | Unsupported hypothesis; do not describe as an existing capability |

## Required falsification questions

For every proposed marker:
1. What exact bytes/pixels/audio samples encode it?
2. What decoder is hypothesized, and what independent evidence motivates that decoder?
3. Does it survive platform processing?
4. Can a blinded evaluator detect it above chance?
5. What is the baseline and matched control?
6. What outcome is being tested: exposure, retrieval proxy, audience composition, watch behaviour, or retention?
7. What alternative explanations could produce the observed difference?
8. What result would falsify the hypothesis?

Do not use phrases such as “the algorithm reads the chip” unless H3 is established. Do not say “the chip targets an audience” unless H4-H5 are established with an appropriate causal design.
