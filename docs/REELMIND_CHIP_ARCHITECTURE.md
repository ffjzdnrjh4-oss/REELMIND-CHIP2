# REELMIND CHIP — architecture (as built and measured; status 2026-12-12)

Evidence stage reached for the marker: **H0 verified, H1 partial (generic ffmpeg/ABR re-encodes), H2 partial (own detector)**. **H3 (platform ingestion), H4 (controlled effect on recommendation), H5 (repeatable) are NOT TESTED.** No source opened so far documents any platform reading a creator-defined marker for ranking (see `research/SOURCE_REGISTER.md` META-010/011). The architecture therefore separates a *lab-verified marking/identification stack* from a *hypothesis about the platform*.

```
source video ──► [Signature engine C]  visual 63-bit DCT hashes / 0.5 s + audio spectral fingerprint ──► registry record
      │                                                       (id = registry key, 28 bit)                 ▲
      ▼                                                                                                   │ nearest-neighbour match
[Marker engine B1] luma block-DCT spread-spectrum, key-derived layout, rate-1/2 conv FEC, CRC-16 ──► export (H.264)
      │                                                                                                   │
      ▼  generic re-encodes / ABR (lab)           [platform: unknown]                                    │
 received file ──► [Detector] blind, key + canvas ──► payload / reject  ───────────────────────────────────┘
```
Modules (all in `reelmind_chip/`, 30 tests): `payload`, `spec`, `dct`, `embedder`, `detector` (independent of the embedder), `fec`, `signature`, `video_io`, `transforms`, `metrics`, `pipeline`, `cli`.

## Why B1 (spread spectrum + FEC) over the alternatives — from measurements only
| criterion | B1 SS+FEC (alpha 8) | B2 QIM (delta 32-40) | C signature alone | E metadata (C2PA/IPTC) |
|---|---|---|---|---|
| survives CRF33/36, 0.75x+CRF28 (EXP-001..005) | 12/12 per real content | 16/16 only at delta>=32 | n/a (no payload) | stripped by re-encode (not tested here; Meta itself says markers can be stripped) |
| survives 540x960 @ 800k ABR (EXP-007) | 8/8 (3-s clips); at 400 kbit/s depends on clip length (EXP-013: 12 s 8/8 at 720w and 540w, 6/8 at 360w) | not tested | n/a | not tested |
| SSIM_Y at that robustness (EXP-002/004) | 0.96-0.98 | 0.89-0.92 | unchanged | unchanged |
| content dependence | fails on smooth gradients, high-frequency noise (EXP-005/006) | not tested | robust to all tested transforms (AUC 1.0, EXP-008) | n/a |
| documented platform use | none found | none found | Instagram documents audio/visual matching for originality (META-011) | C2PA/IPTC AI labels for images only (META-010) |
B3 (neural, Video Seal-class) is literature-only (WM-001/002): not installed; a fair comparison needs torch + weights + licence review + user approval.

## Measured design rules (EXP-010..016, local, one real source video)
1. Survival at low bitrate is **bitrate-driven, not scale-driven** (EXP-010) and **improves with clip length** ~ sqrt(frames) (EXP-013): 3-s boundary statements are conservative.
2. Strength can be lowered on long clips: alpha 5-6 on 12-s clips passes 720w/540w@400k (EXP-014); PSNR_Y 47-49 dB, SSIM_Y 0.990-0.993, size +7..17 %.
3. Geometry: the detector needs the exact block grid; a signed (pad/crop) alignment search with one CRC test recovers offsets up to 21 px (84/84, EXP-012); a scale mismatch of 0.3 % already destroys recovery, so the delivered frame must be rescaled to the exact marked canvas. Whole-frame rescales to rounded ladder sizes (480x854, 480x850) are undone by this rescale and decode 8/8 (EXP-027); only an unknown zoom/crop+scale is a problem.
4. Preflight autotune (`tune.py`) chooses (alpha, floor) per video; it is exactly as protective as the harshest profile in its list (EXP-011/015/016) and returns 'unsafe' for content that cannot carry the mark (3-s smooth/noisy content; 12-s gradients become markable at alpha 8 / floor 0.35 at 3x size).
5. Band/position count (EXP-017..021): at equal PSNR/SSIM, 2-4 first positions survive starved delivery of 3-s clips far better than 10 (EXP-017/019: 26/36 vs 13/36 at equal proxy visibility); on landscape/synthetic content under CRF the benefit is mostly quality/size (EXP-020); on 12-s clips at lower strength there is no advantage (EXP-021). Lower-frequency bands raise |z| but also visibility, and near-DC positions fail through host interference (|z| is not a recoverability proxy).
6. Identification: registry nearest-neighbour matching on content signatures (`registry.py`; EXP-022: 216/216 correct, 215/216 unregistered rejected; in-sample, one video).
7. Audio channel (EXP-023/025): a separate DSSS marker with the same payload/FEC survives lossy re-encoding and resampling down to a host-to-watermark SNR of ~27.5 dB on one recording; needs >= 10.4 s of audio; lost when the audio track is replaced; audibility unmeasured.
8. Multimodal union (EXP-026): the same registry id in both channels recovers where either survives; complementary failures (video starved vs audio replaced), common failure only when both occur.
9. False-positive control: CRC-16 + version rule, 9/20M Gaussian-null trials (EXP-009); empirical 0 in several hundred control decodes per experiment.

## Costs and limits (observed)
Marked CRF-18 export is 1.2-1.4x the unmarked size; export PSNR_Y 40-45 dB; imperceptibility is **not** established (no human test, no VMAF; Video Seal's authors state PSNR/SSIM/VMAF do not capture video artifacts). One real source video. Failure boundaries: CRF36 at low alpha, 360x640@400k, smooth content, unknown geometry.

## Decision rule for any future claim
A statement "the platform reads the marker" needs H3 evidence that is independent of local decoding; "the marker changes distribution" needs H4: randomised, pre-registered, with sample sizes from `docs/EXPERIMENT_PROTOCOL.md` (hundreds of posts for +20 % effects). Views alone are not evidence.
