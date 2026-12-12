# MARKER SPECIFICATION — REELMIND CHIP luma marker v1 (SPEC_VERSION 1)

Status: implemented and locally tested (H0 verified; H1/H2 partial, see VALIDATION_REPORT.md). **Not shown to be read by any platform.** Code: `reelmind_chip/`.

## Payload (48 bits)
`4-bit version (=1) | 28-bit content id | CRC-16/CCITT-FALSE over the first 32 bits`. CRC is an integrity check, not error correction. Redundancy comes from spreading: ~300 blocks/bit/frame at 1280x720 (14,400 blocks / 48), x frames.

## Channel and geometry
Luma plane only, canonical canvas = embedding resolution (default 1280x720), 8x8 orthonormal DCT-II block grid anchored at (0,0). Chroma and audio untouched.

## Key-derived layout (`spec.Layout`)
From SHA-256(`key|SPEC_VERSION|layout`): balanced random block→bit assignment; per block ±1 PN sign for each of 10 DCT positions `(1,3),(3,1),(2,2),(1,4),(4,1),(2,3),(3,2),(2,4),(4,2),(3,3)`; per block/position QIM dither in [0,Δ). Static in time (`temporal="static"`).

## Encoders
- **SS:** `c[u,v] += α · g · sign · (2b−1)`, `g = clip(std(block)/6, 0.35, 2.0)` (activity masking). Output rounded and clipped to 8 bit.
- **QIM:** `c[u,v] ← Q_b(c)` on a lattice of step Δ with half-step offset for bit `b` and per-block dither, 4 positions, no masking.

## Detector (independent module; shares only spec, payload, DCT)
Blind. For each block: SS statistic `Σ sign·c`; QIM statistic `|c−Q0|−|c−Q1|`. Accumulate per bit over blocks and frames; bit = sign of sum; confidence z = S/√ΣS². Detected ⇔ CRC valid ∧ version = 1. Geometry changes: rescale to canvas; crop: search block-grid phase (8x8) and shift (≤2 blocks) on the first frames.

## Operating points tested (EXP-001)
SS α=8 (PSNR_Y 41.4 dB, SSIM 0.954 export, +34% size) · QIM Δ=24 (43.2 dB, 0.953, +24%).

## Falsification conditions for this spec
Fails if (a) exact recovery < 0.5 under the targeted transform set on held-out clips; (b) control false detections exceed 1/16 per decode; (c) a blinded perceptual test detects the marker above chance at the chosen strength (**not yet run**); (d) any platform-ingestion test (H3) shows the marker removed before ingestion or ignored — which would end the platform hypothesis, not the local one.

## Versioning
Any change to positions, layout derivation, payload layout or detector statistic increments `SPEC_VERSION`; old versions must remain decodable by pinned code + config.
