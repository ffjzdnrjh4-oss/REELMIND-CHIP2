# Multimodal Signal and Marker Engineering

## Objective
Design measurable candidate signals, build encoders and independent decoders, and test robustness. The output is a local engineering result unless platform ingestion is independently established.

## 1. Media intake and immutable evidence
- Accept only authorized source assets.
- Compute SHA-256 before transformation; preserve the original read-only.
- Capture file size, container, stream list, codec, resolution, frame rate, rotation, duration, time base, audio layout, subtitle tracks, and metadata.
- Record tool versions, configuration, timestamps, OS, and hardware.
- Keep raw media private; public repository fixtures should be synthetic, licensed, or explicitly cleared.

## 2. Multimodal feature extraction
### Video
Use deterministic frame sampling, scene-change keyframes, and temporal windows. Save frame timestamps and hashes. Track the risk that sparse sampling misses short-lived visual/text features.

### OCR
Preserve raw recognized text, bounding boxes, timestamps, language, confidence, engine/version, preprocessing, and duplicate-merging rules. Manually label a small validation set and calculate precision/recall.

### Audio and speech
Extract audio with a pinned FFmpeg build. Record codec, sample rate, channels, loudness, clipping, and duration. Run ASR with word/segment timestamps; distinguish speech, music, noise, and non-speech events. Validate language and transcription accuracy on a labelled subset.

### Captions and subtitles
Keep post caption, hashtags, burned-in subtitles, and embedded subtitle streams separate. Align speech/OCR/subtitle text with timestamps; do not collapse them into one undifferentiated string.

### Semantic representation
Topic, entities, intent, sentiment/mood, audience concept, narrative, and embedding are model-dependent predictions. Preserve model identifier, checkpoint, prompt/template, confidence, and human review. Do not convert vague model labels into ground truth.

## 3. Candidate marker channels
For each channel, create its own specification and experiment:
1. **Visible OCR-readable text:** test legibility, placement, reading order, duration, localization, accessibility, and semantic relevance.
2. **Caption/hashtag text:** test exact wording and meaning separately from creative quality.
3. **Spoken words/audio:** separate transcript semantics from music/acoustic features.
4. **Subtitles:** compare burned-in text and subtitle streams; verify what is present in the delivered asset.
5. **Pixel/frequency-domain signal:** define payload, synchronisation, modulation, detector, robustness and distortion; quantify perceptual quality.
6. **Container metadata:** identify exact field, value, container and export path; assume it may be stripped or ignored.
7. **Steganographic/non-visible payload:** treat as an unverified channel. Define detector and threat model, then test survival and false-positive behaviour. Never infer platform access or ranking use from local recovery.

A truthful content marker should describe actual content, not misrepresent what the video contains or attempt to evade safety/recommendation restrictions.

## 4. Payload/decoder specification template
- Payload schema ID and version.
- Exact semantic fields, allowed vocabulary, character/bit encoding, and maximum size.
- Encoder and decoder source version.
- Channel (pixels, audio, text, subtitle, metadata, etc.).
- Synchronisation and error correction.
- Expected transformations and failure modes.
- Human-visible / audible impact and accessibility review.
- Detector operating threshold.
- Baseline, sham payload, positive control, and no-payload control.
- Security/privacy risks and rights to modify the media.
- Definition of successful local recovery and a falsification rule.

## 5. Robustness matrix
Test only transformations relevant to the intended channel:
- video re-encode with codec/bitrate/preset variation;
- resolution scaling, aspect-ratio conversion, frame-rate conversion;
- crop, padding, rotation, colour transforms;
- frame interpolation or frame dropping;
- audio codec/rate changes, loudness normalisation, resampling;
- subtitle burn-in or stripping;
- file remux and metadata stripping;
- platform upload/download processing only through authorized methods.

Measure BER, exact recovery, detector precision/recall, false alarms, signal distortion, and human/perceptual impact. Store every test case and transformation config.

## 6. Model validation
Use labelled ground truth, separate training and test data, avoid leakage between near-duplicate clips, and split by creator/session/time when required. Compare the model with simple baselines. Report calibration and subgroup error rates.

## 7. Tool candidates
See `trusted-skills-tools-and-models.md`. Candidate tools include FFmpeg/ffprobe, OpenCV, PySceneDetect, PaddleOCR/Tesseract, Whisper-compatible ASR, librosa, and pretrained vision/audio encoders. Verify build options, package versions, model weights, and licenses separately before installation.

## 8. Output
Produce:
- media manifest and source hash;
- feature JSON with timestamps/provenance;
- payload specification;
- encoder/decoder tests;
- robustness/detection curves;
- human review and perceptual-quality note;
- known failure modes;
- evidence stage attained (H0–H5).
