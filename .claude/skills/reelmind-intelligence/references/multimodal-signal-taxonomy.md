# Multimodal Signal Taxonomy for Short-Form Video

Version: 1.0 — 2026-12-11

## Purpose

Define what REELMIND can measure locally in a video file and keep it separate from claims about what Instagram extracts or uses. A local analyzer describes the asset; it does not reveal the platform's internal feature vector.

## Signal families

| Family | Locally measurable features | Candidate extraction methods | Platform-use status |
|---|---|---|---|
| Container/technical | container, codecs, dimensions, frame rate, bitrate, duration, rotation, stream layout, timestamps, metadata tags | ffprobe / MediaInfo | Unknown per feature; do not assume metadata is used for recommendations |
| Visual composition | frame embeddings, objects, scenes, faces only where appropriate, motion, color, shot changes, camera movement, visual density | OpenCV, PySceneDetect, pretrained vision encoders | Meta discloses visual recognition/object detection generally; exact Reels features unknown |
| On-screen text | OCR text, bounding boxes, language, position, duration, confidence, reading order | PaddleOCR, Tesseract, EasyOCR; sample frames and deduplicate | Meta discloses text extraction generally; exact Reels OCR pipeline and ranking use unknown |
| Audio | speech transcript, language, speaker turns, music/non-speech classification, acoustic events, loudness, tempo proxies | Whisper-family ASR, audio classifiers, librosa | Meta discloses audio recognition generally; exact Reels feature use unknown |
| Captions/subtitles | caption text, timing, language, subtitle stream type, alignment to speech | ffprobe, subtitle parsers, ASR alignment | Platform ingestion and ranking use unknown |
| Semantic | topic, entities, intent, sentiment/mood labels, audience concept, similarity embedding | text/video embedding models, controlled taxonomies | Meta describes topic/genre classification and similarity; exact labels/models unknown |
| Temporal/narrative | hook timing, scene sequence, text/audio alignment, pacing, transitions, payoff position | scene segmentation + timestamped OCR/ASR | Hypothesis space for experiments, not established platform signals |
| Publication/context | caption, hashtags, mentions, account category, post time, public insights | official exports/API where available, manual annotation | Some context and user-author interaction signals are publicly described; exact weights unknown |

## Local pipeline

1. Preserve the original input unchanged; compute SHA-256.
2. Extract technical metadata with a pinned ffprobe build.
3. Decode a reproducible frame sample (for example: fixed interval plus scene-change keyframes). Store timestamps and sampling policy.
4. Run OCR on sampled frames; retain text, box coordinates, confidence, timestamp, model/version.
5. Extract audio to a lossless working format; run ASR and audio feature extraction; preserve timestamps and model/version.
6. Detect scenes and summarize temporal structure.
7. Generate visual/text/audio embeddings only with named, version-pinned models and documented licenses.
8. Build a normalized JSON record. Never replace raw evidence with an LLM-generated summary.
9. Validate against schema; save derived artifacts separately from immutable raw assets.
10. Re-run after controlled transcoding/upload-download only when legally and technically permitted; compare hashes, metadata, frame/audio/OCR/ASR survival.

## Suggested JSON record

```json
{
  "asset_id": "sha256:<hex>",
  "source": {"filename": "clip.mp4", "sha256": "<hex>"},
  "technical": {"container": "mp4", "video_codec": "h264", "width": 1080, "height": 1920, "fps": 30.0, "duration_s": 18.2},
  "frames": [{"t_s": 0.0, "sha256": "<frame-hash>", "scene_id": 0}],
  "ocr": [{"t_start_s": 1.2, "t_end_s": 3.4, "text": "example", "confidence": 0.91, "bbox": [0,0,1,1], "model": "name@version"}],
  "asr": [{"t_start_s": 0.4, "t_end_s": 1.1, "text": "spoken words", "language": "en", "model": "name@version"}],
  "captions": {"text": "", "hashtags": []},
  "semantic_annotations": [{"label": "topic", "value": "example", "annotator": "human", "confidence": null}],
  "provenance": {"pipeline_version": "0.1.0", "created_utc": "ISO-8601"}
}
```

The schema is illustrative; formal JSON Schema and tests should be added before production use.

## Tool shortlist — verify versions and licenses before pinning

- FFmpeg / ffprobe — decode, transcode, inspect streams and metadata: https://ffmpeg.org/ ; https://github.com/FFmpeg/FFmpeg
- OpenCV — frame processing, image operations, optical-flow and CV primitives: https://github.com/opencv/opencv
- PySceneDetect — shot/scene boundary detection and frame export; BSD-3-Clause: https://github.com/Breakthrough/PySceneDetect
- PaddleOCR — OCR toolkit; Apache-2.0: https://github.com/PaddlePaddle/PaddleOCR
- Tesseract OCR — OCR engine: https://github.com/tesseract-ocr/tesseract
- Whisper — speech recognition research/code: https://github.com/openai/whisper
- librosa — audio/music analysis: https://github.com/librosa/librosa
- Hugging Face Transformers — model inference interfaces; inspect each model's separate license: https://github.com/huggingface/transformers

Do not install a “mega-skill” or random repository blindly. Audit maintenance, pinned releases, transitive dependencies, model weights, license compatibility, security advisories, and hardware requirements first.

## Validation tests

- Metadata parser handles missing/rotated/multi-audio-stream files.
- Frame sampler is deterministic for same file + config.
- OCR preserves timestamps and confidence; duplicate text across adjacent frames is handled explicitly.
- ASR timestamps are monotonic and within media duration.
- Transcode comparison records changed streams and lost metadata rather than assuming preservation.
- Same pipeline version yields stable structured outputs within documented tolerance.
- Every feature includes provenance (tool/model/version/config).
