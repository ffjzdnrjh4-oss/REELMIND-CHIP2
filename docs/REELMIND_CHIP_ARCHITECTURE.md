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
| survives 540x960 @ 800k ABR (EXP-007) | 8/8 | not tested | n/a | not tested |
| SSIM_Y at that robustness (EXP-002/004) | 0.96-0.98 | 0.89-0.92 | unchanged | unchanged |
| content dependence | fails on smooth gradients, high-frequency noise (EXP-005/006) | not tested | robust to all tested transforms (AUC 1.0, EXP-008) | n/a |
| documented platform use | none found | none found | Instagram documents audio/visual matching for originality (META-011) | C2PA/IPTC AI labels for images only (META-010) |
B3 (neural, Video Seal-class) is literature-only (WM-001/002): not installed; a fair comparison needs torch + weights + licence review + user approval.

## Costs and limits (observed)
Marked CRF-18 export is 1.2-1.4x the unmarked size; export PSNR_Y 40-45 dB; imperceptibility is **not** established (no human test, no VMAF; Video Seal's authors state PSNR/SSIM/VMAF do not capture video artifacts). One real source video. Failure boundaries: CRF36 at low alpha, 360x640@400k, smooth content, unknown geometry.

## Decision rule for any future claim
A statement "the platform reads the marker" needs H3 evidence that is independent of local decoding; "the marker changes distribution" needs H4: randomised, pre-registered, with sample sizes from `docs/EXPERIMENT_PROTOCOL.md` (hundreds of posts for +20 % effects). Views alone are not evidence.
