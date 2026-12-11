---
name: reelmind-media-lab
description: Design and implement reproducible local video inspection pipelines for metadata, frames, scene boundaries, OCR, audio, ASR, captions, embeddings, and feature provenance for REELMIND research.
---

# REELMIND Media Lab

## Mission
Build a reproducible local measurement pipeline for short-form video assets. The pipeline measures the file; it does not claim to reproduce Instagram's private perception or ranking systems.

## Mandatory reading
- `../reelmind-intelligence/references/multimodal-signal-taxonomy.md`
- `../reelmind-intelligence/references/marker-signal-evidence.md`
- `../reelmind-intelligence/references/experiment-program.md`

## Recommended pipeline
1. Hash and preserve raw input.
2. Inspect streams and metadata with FFmpeg/ffprobe.
3. Sample frames deterministically and detect scenes with OpenCV/PySceneDetect.
4. Extract on-screen text with OCR; preserve bounding boxes, timestamps, confidence, language, model/version.
5. Extract audio and run ASR; preserve word/segment timestamps and model/version.
6. Parse embedded subtitle streams separately from burned-in subtitles.
7. Add semantic labels and embeddings only with pinned model IDs, revisions, and license review.
8. Emit validated JSON plus human-readable report.
9. Compare transformed variants; record changes and losses.
10. Add tests and fixtures for every parser and transformation.

## Tool selection gate
Before adding a dependency, inspect:
- official repository and maintainer,
- latest release and maintenance activity,
- license for code and model weights separately,
- dependency tree and known vulnerabilities,
- supported Python/CUDA/OS versions,
- reproducibility and resource requirements.

Preferred starting points: FFmpeg/ffprobe, OpenCV, PySceneDetect, PaddleOCR or Tesseract, Whisper-compatible ASR, librosa. These are candidate tools, not automatically approved dependencies. Pin exact versions before use.

## Security and privacy
No cookies, access tokens, passwords, MFA secrets, or private user identifiers in source control. Use only assets and data the project is authorized to process. Keep raw media access restricted and avoid committing personal or copyrighted source videos without permission.

## Definition of done
A pipeline is deterministic within documented tolerances, tested on known fixtures, versioned, license-reviewed, and emits provenance for every derived feature. No unsupported claims about Instagram's internal processing.
