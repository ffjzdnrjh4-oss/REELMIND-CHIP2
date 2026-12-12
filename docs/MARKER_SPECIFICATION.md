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

## Revision 2 additions (code in `reelmind_chip/`, SPEC_VERSION unchanged = 1; options are explicit in `Params`)
- **FEC option (`Params.fec=True`)**: the 48-bit payload (4 ver | 28 id | 16 CRC) is encoded with a rate-1/2, K=7 convolutional code (generators 133/171 octal, zero tail) into 108 symbols; blocks are assigned to the 108 symbols; the detector forms per-symbol z = S/sqrt(Q) and decodes with a maximum-correlation soft Viterbi (`fec.py`; vectorised batch version cross-checked against a reference). Detection rule unchanged: CRC-16 valid AND version = 1. Evidence: EXP-003 (paired, p=1e-5). Behaviour: threshold ("cliff"), not graceful degradation.
- **Masking floor (`Params.mask_floor`, default 0.35)**: minimum block gain in the SS masking rule; 0 leaves perfectly flat blocks unmarked. EXP-004/005/006: 0.05 is fine for dark text-on-black footage, but smooth gradients need >= 0.35 and are still marginal (0/12 below, 6/12 at 0.35, 3.9x size). The floor must be chosen per content; use `python -m reelmind_chip preflight` on the actual video.
- **Detector weighting option** (`weighting="inv_e"`): tested and **not adopted** (EXP-003 H_W1 falsified).
- **Registry id**: the 28-bit id is a registry key assigned at registration. A hash of the content signature is not stable under re-encoding (EXP-008 H_S4), so the recovered file is matched to its record by nearest-neighbour distance on `signature.py` fingerprints.
- **Canvas**: width and height must be multiples of 8; the detector rescales a received file to the marked canvas (tested: 0.75x, 0.5x, 2/3x portrait, ABR down to 540x960@800k; fails at 360x640@400k, cause not isolated).
- **Not handled**: unknown crop/pad/offset beyond a 16-px crop with alignment search (raw mode only, EXP-001), rotation, mirror, screen recording, audio channel.
