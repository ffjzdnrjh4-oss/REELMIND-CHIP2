# Multimodal AI and Video Engineering — Technical Syllabus

## Content modalities
- Visual frames: objects, scenes, actions, composition, text, and temporal changes.
- Text: captions, hashtags, subtitles, OCR, language, semantics, and layout.
- Audio: speech, music, sound events, language, and timing.
- Metadata: container, codec, dimensions, frame rate, bitrate, timestamps, and track structure.

## Computer vision
- Image preprocessing and frame sampling.
- Scene and shot boundary detection.
- Object and action recognition.
- Image/video embeddings and similarity.
- OCR detection, recognition, and reading order.
- Evaluation with precision, recall, error analysis, and representative test sets.

## Audio and speech
- Audio extraction and normalization.
- Voice activity detection.
- Automatic speech recognition.
- Language identification and timestamp alignment.
- Sound-event and music descriptors.
- Respect copyright, privacy, and consent when processing recordings.

## Video engineering
- Containers versus codecs.
- H.264/H.265/AV1 and common audio codecs.
- Resolution, frame rate, bitrate, keyframes, color spaces, and chroma subsampling.
- Variable frame rate and timestamp handling.
- Metadata inspection and platform transcoding.
- Reproducible FFmpeg/ffprobe pipelines.

## Critical distinctions
- A signal existing in a local file does not prove it is preserved after upload.
- A signal being preserved does not prove the platform reads it.
- A platform reading a signal does not prove it influences recommendations.
- A measured correlation does not prove a causal ranking effect.
