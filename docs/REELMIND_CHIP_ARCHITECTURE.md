# REELMIND CHIP — architecture (as built and measured; lab-hardening status 2026-12-12)

Evidence stage reached for the marker: **H0 verified; H1 partial (generic ffmpeg re-encodes, ABR ladders and edit chains, not Instagram's pipeline); H2 partial (our own detectors plus two blinded clean-room decoders written from `docs/CLEAN_ROOM_SPEC.md`, EXP-041/041b).** **H3 (platform ingestion), H4 (controlled effect on recommendation) and H5 (repeatability) are NOT TESTED.** No source opened so far documents any platform reading a creator-defined marker for ranking (`research/SOURCE_REGISTER.md`, META-010/011). The architecture therefore separates a *lab-verified marking/identification stack* from an *unproven hypothesis about the platform*. Nothing in this repository was published or sent to any platform.

```
source ──► [registry / signature]  28-bit id (registry key; content signatures are not stable hashes)     ▲ closed-set candidates
   │
   ├─► VIDEO marker  luma 8×8 block-DCT spread spectrum, key-derived layout, FEC(R=½,K=7)+CRC-16, activity gain
   │        optional: + pilot constellation (K sinusoids) for rotation/mirror/scale/crop/screen-record sync
   └─► AUDIO marker  DSSS 0.5–4 kHz bursts, same payload+FEC, level chosen per host (`--audio-db auto`)
   ▼
 export (H.264/AAC) ──► [lab transforms / platform: UNKNOWN] ──► received file
   ▼
 detectors: video blind or closed-set (per-file decoy null) [+ pilot geometry sync]; audio v2 (whitened STFT, non-coherent sync);
 optional joint decoding (maximal-ratio combining of the two z vectors) ──► payload / id or reject
```
Modules (`reelmind_chip/`, 85 tests; one module per measured idea, options off by default when they cost visibility): `payload`, `spec`, `dct`, `embedder`, `detector` (independent of the embedder), `fec`, `closed_set`, `geometry` (pilots), `fusion`, `audio_marker` (v1 embed), `audio_v2` (detector, autotune, selection-matched null), `audio_codecs`, `signature`, `registry`, `tune`, `perceptual` (proxies), `metrics`, `video_io`, `transforms`, `pipeline`, `lab`, `cli`. Rejected alternatives kept for the record: `geometry_tile`, `informed`.

## Chosen architecture and why (from measurements only; details in `docs/COMPETING_ARCHITECTURES.md`)
| layer | choice | key measurements |
|---|---|---|
| video base | spatial spread spectrum in the block-DCT domain + FEC, activity-gated, closed-set decoding where ids are known | EXP-001/003, EXP-029 (69/70, α8, four sources, corrected), EXP-042 (a8 closed-set 98/98 on seven new sources, 0 false acceptances in 328 control tests), EXP-035 (48/48 non-geometric edits) |
| geometry | key-derived pilot constellation, **optional** (cost disclosed); constellation-search fallback and 128-maximum translation refinement (default); **pilot-free dihedral route** (`detect --dihedral`) for flips / 90° rotations | EXP-033/035/042: base 0/132 vs pilot1.5 130/132 on nine geometric transforms; EXP-043/046/048/050: K12 α0.6 core 129/132 (3-s clips), K12 α0.45 core 39/40 (8-s clips, sync 200 frames); EXP-050: dihedral route on the unpiloted marker hflip/rot180/rot90 16/16 each, mirror + 0.75× + CRF 33 15/16 |
| audio | DSSS v2 detector, non-coherent whole-layout sync, per-host closed-loop level | EXP-034/036/040; −44 dB 30/35 vs 15/35 (preamble sync); autotune held-out recovery 94.5 % at mean −46 dB vs 75.8 % at a fixed −44 dB |
| fusion | joint decoding **optional** (not the default) | EXP-039b: fused closed-set 136/162 vs best single 111/162; the registered "rescue" count (≥ 10) was not met (5) |
| verification | two independent clean-room decoders | EXP-041/041b: 28/28 video, 22/22 audio marked files recovered, 0/24 false detections |
| codecs | none (default marker, no pilots) | EXP-051: x265 crf 28/34, SVT-AV1 crf 35/45, libaom crf 35/45, H.264 ×2 and ×4 generations, AV1 → H.264 chain: 16/16 closed-set each; two cumulative ×0.75 downscales + 2 generations 12/16 (limit) |
| rejected | QIM, tile lattice, Watson-driven amplitude, informed embedding, temporal luma channel, chroma-plane marker (EXP-045) | each with its measured reason in `COMPETING_ARCHITECTURES.md` |

## Measured design rules
1. Survival at low bitrate is **bitrate-driven, not scale-driven** (EXP-010) and improves with clip length ≈ √frames (EXP-013): 3-s boundary statements are conservative.
2. **Visibility must be controlled directly, not through a fixed α**: the same α8 gives mean Watson D from 2.2 (`pbc`) to 9.9 (`bolt`) across seven sources (EXP-042; 1.3 vs 4.2 spread in EXP-032), PSNR_Y 32–43 dB, file size ×1.1–1.9 at CRF 18. All proxies are unvalidated; **the human test (`experiments/human_test`) has not been run**.
3. Closed-set identification (EXP-030/031/032/042) moves the usable operating point to lower visibility (α4.5 recovers 22/24 harsh cells vs α8 for the blind decoder) and rescues most blind failures; its false-alarm control needs the **per-file null σ** from decoy-key decodes (video null scale varies 1.2–6.1 per file; a global σ gave 24/252 false alarms).
4. FEC is necessary (EXP-003, p = 1e-5); the decision is a cliff, not a slope. CRC-16 + version rule: 9 false in 2·10⁷ Gaussian-null trials (EXP-009); 0 false acceptances in every control set since (hundreds–thousands of decodes per experiment).
5. Geometry: without pilots only a block-grid shift (≤ 21 px) or a rescale to the exact canvas is recoverable (EXP-012/027); a scale error of 0.3 % is fatal. With pilots the 2×2 matrix (rotation, scale, mirror) and translation are estimated blind from the temporal-mean frame (EXP-033/035/042). Number of pilots matters more than amplitude (K ≥ 12; EXP-037). The translation search must refine many raw maxima on large frames (EXP-049/050: the true 1080p translation had raw rank 49 of 316 553, so N = 24 missed it; N = 128 default), and an exhaustive constellation search (decoy-constellation null) is the fallback when the peak matcher fails (EXP-050). **Flips and 90° rotations do not need pilots**: the dihedral route recovers them from the unpiloted marker (EXP-050, 63/64). Known weak cases: mirror + downscale 0.75 + CRF 33 *with pilots* (pilots destroyed; use the dihedral route), pilot frequencies beyond Nyquist after a strong downscale (EXP-033: 0.6× gave 3/6 with pilots), Ken-Burns zoom, picture-in-picture at small scale, projective (keystone) warps (probe: `experiments/explorations/scale_boundary`).
6. Audio: sync, not payload, was the limiting factor; whitening the detector (EXP-034) and the non-coherent whole-layout search (EXP-036) lowered the usable level by ≈ 18 dB versus v1; the decoy null must repeat the sync search (EXP-039b/ERRATA, ×1.18 selection bias); the level needs per-host tuning (EXP-040: noise-like hosts need louder levels; some hosts are UNSUITABLE). Audibility is judged only by proxies; **no listening test exists**.
7. The fixed-lag audio detector fails under any time-scale change (even 0.01 %); the joint (lag, time-scale) search (`--audio-rate-scan`, EXP-047) recovers plain-resampling retimes up to 0.15 % (209/252 vs 0/252) but not larger or pitch-preserving tempo edits; the video marker survives speed edits ×0.5–×1.25 (EXP-035). That asymmetry is one reason for two channels.
8. Joint decoding helps where either channel is partly lost (136 vs 111 closed-set cells) but does not rescue cells both channels fail; unmarked audio no longer harms it once the null is selection-matched (EXP-039b).
9. A marker that decodes locally is **not** evidence that any platform ingests it (CLAUDE.md evidence ladder).

## Costs and limits (observed)
- α8 at CRF-18 export: file size ×1.1–1.9 depending on source (EXP-042; the older "+7…+40 %" figures were for α5–6 on 12-s clips); pilot1.5 adds ≈ +110 % Watson D and ×1.7 size on top (EXP-042); the recommended K12 α0.6 (3-s clips) adds ≈ +24 % D and +5 % size, K12 α0.45 (≥ 8-s clips, `--sync-frames 200`) ≈ +12 % D and +4 % size (EXP-048/050; unvalidated proxies).
- Imperceptibility is **not** established: proxies only, no human test, no VMAF (libvmaf absent; installing it needs approval).
- Material limits: smooth gradients need a high masking floor and a large size cost; noise-like audio hosts need louder audio; 3-s clips are the hard case; low-resolution (≤ 576p) sample footage dominates the corpus; sample footage is surveillance/demo-style, not creator content.
- Not handled: projective warps, time-varying zoom, audio retiming beyond 0.15 % or pitch-preserving, cumulative downscales ≈ 0.56× with several generations on some sources (EXP-051: 12/16), both channels destroyed, platform-side re-encoding that we have not modelled (H3).

## Decision rule for any future claim
A statement "the platform reads the marker" needs H3 evidence independent of local decoding; "the marker changes distribution" needs H4: randomised, pre-registered, with sample sizes from `docs/EXPERIMENT_PROTOCOL.md` (hundreds of posts for +20 % effects). Views alone are not evidence. The first platform step (P1, `docs/PLATFORM_PILOT_PROTOCOL.md`) has **not** been run and needs the owner's separate permission.
