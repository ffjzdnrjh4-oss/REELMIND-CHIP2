# VALIDATION REPORT — EXP-001 (local marker robustness, Architecture B)

> **Scope note (2026-12-12).** This file is the **EXP-001 validation report** (one source video, 3-s segments) and is kept as the historical baseline. Its caveats (α8 over-strong, QIM combo failure unexplained, one source) were later addressed: FEC and closed-set decoding (EXP-003, 030/031), replication on 4 + 7 further sources (EXP-029, 042; 69/70 and 98/98 closed-set at α8), geometry pilots (EXP-033/035/037/042/043), the audio channel (EXP-034/036/040), joint decoding (EXP-039b) and two blinded clean-room decoders (EXP-041/041b). The current evidence summary is `docs/REELMIND_CHIP_ARCHITECTURE.md`; the per-architecture comparison is `docs/COMPETING_ARCHITECTURES.md`. **H3–H5 remain NOT TESTED.**


**Evidence stage reached: H0 VERIFIED, H1 PARTIALLY VERIFIED (generic ffmpeg re-encodes only), H2 PARTIALLY VERIFIED (own independent decoder only). H3 / H4 / H5: NOT TESTED.** Nothing here shows Instagram reads or uses the marker.

Protocol and hypotheses were committed before any run (`ed97429`); dev selection committed before the test run (`efb6517`). Data: `experiments/EXP-001-marker-ss-vs-qim/` (`results-dev.jsonl`, `results-test.jsonl`, `summary-test.json`, `results-table.md`, `exact-recovery.svg` — SVG generated, not visually inspected). Environment: FFmpeg 6.1.1, Python 3.13, numpy 2.5.3, 4 CPUs. Source: 1280x720/30 fps clip, SHA-256 prefix `cc81f9d97e96230f`; not stored in repo.

## Setup (summary)
48-bit payload (4 ver | 28 id | CRC-16) spread over 14,400 luma 8x8 blocks per frame, 3-second segments (90 frames), exported H.264 CRF 18, then re-processed. Methods: **SS** = additive spread spectrum on 10 mid/low DCT positions with activity masking; **QIM** = dithered quantisation index modulation on 4 positions. Dev segment (2–5 s) tuned strength under a pre-registered rule (PSNR_Y >= 40 dB, best exact recovery at CRF 33); **held-out** test segments at 14–17 s and 28–31 s were never used for tuning. 8 random keys/payloads per segment per method (n = 16 per cell). Exact recovery = valid CRC and all 48 bits equal.

## Dev sweep (3 trials, one segment)
| method | strength | PSNR_Y (pre-codec) | exact @CRF28 | exact @CRF33 |
|---|---|---|---|---|
| ss | 1 / 2 / 4 / **8** | 59.1 / 52.7 / 46.5 / **40.7** | 0/3, 0/3, 3/3, 3/3 | 0/3, 0/3, 0/3, **3/3** |
| qim | 8 / 16 / **24** / 32 / 40 | 52.0 / 46.6 / **43.2** / 40.8 / 38.9 | 0/3, 3/3, 3/3, 3/3, 3/3 | 0/3, 0/3, **3/3**, 3/3, 3/3 |
Selected: SS strength 8, QIM Δ=24 (40 dB excluded Δ=40).

## Held-out test (n = 16 per cell; Wilson 95% in brackets; mean BER)
| transform | SS α=8 | QIM Δ=24 |
|---|---|---|
| none (export) | 16/16 (0.81–1.00), 0.000 | 16/16, 0.000 |
| H.264 CRF 23 | 16/16, 0.000 | 16/16, 0.000 |
| H.264 CRF 28 | 16/16, 0.000 | 16/16, 0.000 |
| H.264 CRF 33 | 16/16, 0.000 | **8/16 (0.28–0.72), 0.050** |
| CRF 28 twice | 16/16, 0.000 | 16/16, 0.000 |
| H.265 CRF 28 | 16/16, 0.000 | 16/16, 0.000 |
| scale 0.75 → rescaled by detector | 16/16, 0.000 | 16/16, 0.000 |
| 24 fps | 16/16, 0.000 | 16/16, 0.000 |
| crop 16 px at offset (5,3), grid search | 16/16, 0.000 | 16/16, 0.000 |
| scale 0.75 + 24 fps + CRF 28 | 16/16, 0.000 | **0/16 (0.00–0.19), 0.327** |

Controls (valid-CRC false detections): unmarked through the same pipeline 0/80 per method (Wilson upper 4.6%); wrong-key "sham" 0/160 per method (upper 2.3%). A 2^-16 analytic rate cannot be demonstrated with this many decodes.

## Quality / cost of the marker (mean over 16 clips)
| | SS α=8 | QIM Δ=24 |
|---|---|---|
| PSNR_Y of embedding (pre-codec) | 41.4 dB (min 39.4) | 43.2 dB |
| PSNR_Y / SSIM_Y marked vs unmarked CRF18 export | 39.95 dB / **0.954** | 42.2 dB / 0.953 |
| export size vs unmarked | **+34%** | **+24%** |
| embed time (90 frames, 720p) | 1.4 s | 1.4 s |

## Hypothesis verdicts (as pre-registered)
- **H_B1 (SS exact >= 0.9 at CRF28, held-out):** point estimate 16/16; Wilson lower bound 0.81 < 0.9, so "≥ 0.9" is **supported but not established with 95% confidence**; not falsified.
- **H_B2 (QIM less robust than SS under resampling, falsified if QIM >= SS at scale_0.75):** **FALSIFIED in the stated form** (16/16 vs 16/16). Separate, exploratory observation: QIM collapses under the combined transform and at CRF 33; SS does not.
- **H_ctrl:** supported (upper bounds 4.6% / 2.3% < 6.25%), limited by control count.

## Caveats that limit every conclusion
1. Strength selection rule rewarded the strongest allowed setting; **SS α=8 is far stronger than needed** for most transforms (dev: α=4 survives CRF28). Recovery at α=8 says nothing about the minimum-distortion operating point.
2. **Imperceptibility is not demonstrated.** PSNR 40 dB is a weak proxy; SSIM 0.954 and +34% bitrate suggest a non-trivial footprint, plausibly more visible in dark flat frames (this clip is mostly dark). No human perception study, no VMAF (libvmaf not available).
3. Transformations are generic ffmpeg settings, **not Instagram's pipeline**. Video channel only; audio untouched. One source video, 3 s segments, one codec library version.
4. Detector is blind but needs the key and canvas geometry; crop test assumed an unmarked-border crop with grid search over <=2 blocks of shift. Rotation, mirroring, large crops, screen recording and re-framing (e.g. 16:9→9:16) are **not tested** and would break the block grid.
5. QIM combo failure cause is **unexplained** (hypothesis: accumulated quantisation + scaling noise exceeds Δ/4); diagnostic pending.
6. Static pattern across frames; temporal "pn" mode not evaluated.
