---
name: reelmind-marker-lab
description: Specify and prototype machine-readable markers for REELMIND CHIP across video, image, audio, text, subtitle, and metadata channels; build independent decoders and test signal survival, detectability, robustness, and false positives.
---

# REELMIND Marker Lab

## Mission
Design and validate candidate media-marker mechanisms as local engineering systems. The intended platform-recognition effect is a separate hypothesis and must never be implied by successful local decoding.

## Required reading
- `.claude/skills/reelmind-master/references/multimodal-and-marker-lab.md`
- `.claude/skills/reelmind-master/references/mathematics-and-measurement.md`
- `.claude/skills/reelmind-intelligence/references/marker-signal-evidence.md`
- `.claude/skills/reelmind-intelligence/references/experiment-program.md`

## Required design record
Every marker must have:
- stable schema/version and semantic definition;
- exact channel and insertion method;
- encoder, decoder and synchronization method;
- capacity, error-correction and detection-threshold design;
- baseline, sham and positive controls;
- transformations and threat/failure model;
- BER, exact recovery, false-positive and false-negative metrics;
- perceptual/accessibility impact;
- provenance, rights and privacy review;
- falsification condition.

## Engineering workflow
1. Choose one channel and one narrow use case.
2. Establish a no-marker baseline and synthetic positive control.
3. Implement encoder and decoder independently where practical.
4. Test round-trip recovery on clean files.
5. Test noise/transformation robustness with repeatable configurations.
6. Measure false positives on marker-free files.
7. Compare perceptual quality and semantic integrity.
8. Document which transformations destroy or distort the marker.
9. Only then consider permitted platform upload/download tests.
10. Report the highest H0–H5 evidence stage actually reached.

## Non-negotiable boundary
A marker that decodes locally is not evidence that Instagram ingests it. A difference in Reels performance is not proof of a hidden-marker mechanism. H3/H4/H5 require distinct evidence, controls and replication. Do not build deceptive content, fake engagement, bot traffic, or policy-evasion mechanisms.

## Output
Produce a versioned payload specification, encoder/decoder implementation, synthetic fixtures, test report, robustness curves, failure analysis, and evidence-stage statement.
