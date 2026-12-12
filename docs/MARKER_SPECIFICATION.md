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

## Revision 3 additions (lab-hardening phase, SPEC_VERSION unchanged = 1; every item below is an explicit option and has an experiment)
Exact signal definitions with test vectors for independent implementers: `docs/CLEAN_ROOM_SPEC.md` (EXP-041).
- **Watson-style perceptual embedding (`Params.perc="watson"`)**: amplitude = strength × per-coefficient JND mask. Does **not** beat the activity gain on equal-proxy-visibility terms (EXP-032, H_W1 not supported); kept as an option, not the default.
- **Closed-set identification** (`closed_set.py`, EXP-030/031): correlate the 108 per-symbol statistics with the codewords of a known id list; threshold = per-file calibrated null σ × √108 × Φ⁻¹(1−α/N) with σ from decoy-key decodes of the same file (null z scale varies 1.2–6.1 across files). Needs a registry; gives the same recovery at ≈ 35 % lower Watson-D proxy than blind decoding.
- **Geometry pilots** (`geometry.py`, EXP-033/037): K key-derived sinusoids added to luma; blind recovery of the 2×2 matrix and translation from the temporal-mean frame; recovers rotation/mirror/scale/crop/screen-record at a **measured cost** (Watson-D proxy +55…+140 %, size +14…+39 %); optional, off by default. The periodic-tile lattice alternative (`geometry_tile.py`) was **rejected** (EXP-033). A global temporal-luma channel was explored and not pursued (`experiments/explorations/temporal_luma/NOTE.md`).
- **Informed (host-aware) per-symbol gains** (`informed.py`, EXP-038): **not adopted** (no gain at harsh settings).
- **Audio marker v2** (`audio_v2.py`, EXP-034/036): same embedding as v1 (`audio_marker.py`; verified identical at beta = 0); detector = STFT cross-correlation whitened by the smoothed received power, per-symbol statistic z with z > 0 ⇔ coded bit 1, **non-coherent whole-layout synchronisation** (candidate lags from an energy-normalised cross-correlation summed over all 116 symbols and repeated copies), copy combining Σz/√n. Measured: 6 of 7 hosts decode through AAC/MP3/Opus at −44 dB (v1: 71 % at −26 dB). Open limits: stationary noise hosts, reverberant acoustic paths, music 6 dB louder than the voice, time-scale changes (tempo ≠ 1).
- **Null calibration for audio** must be selection-matched (`audio_v2.null_z`: every decoy key runs its own sync search); decoys evaluated at the true key's lag understate the null scale by ≈ 18 % (`experiments/ERRATA-audio-null-selection.md`).
- **Closed-loop audio level** (`audio_v2.autotune_level`, EXP-040) and **joint audio+video decoding** (`fusion.py`, EXP-039/039b): see their reports for the verdicts; neither says anything about a platform.
- Deliberately **unchanged**: the payload (48 bits), the FEC code, the block-DCT positions and the layout derivation (`CLEAN_ROOM_SPEC.md` is normative for them).

## Revision 4 additions (lab-hardening phase 2, SPEC_VERSION unchanged = 1; payload, FEC, layout derivation, DCT positions and key derivation are **unchanged**; `CLEAN_ROOM_SPEC.md` rev 2.1 stays normative for them)
- **Audio start-lag search** (`audio_v2.MAX_LAG_S = 12.0`, EXP-044): the default search window is ±12 s around the expected start (was ±2 s), so layouts whose first copy was trimmed are found through a later complete copy (trimmed cells 96/96 vs 0/96; untrimmed cells and controls unchanged: 68/84 both, 0/56 false detections). EXP-034…043 used ±2 s.
- **Audio level policy** (`--audio-db auto`, `audio_v2.autotune_level`, EXP-040): lowest level at which AAC-64, AAC-32 and MP3-64 all decode, +4 dB margin, floored at −48 dB (the floor is a post-hoc rule, not validated out of sample), refused for hosts the closed loop marks UNSUITABLE. Fixed levels remain available.
- **Pilot sync** (`geometry.N_LOCAL_MAXIMA = 24`, EXP-046): the translation candidates are ranked by their refined phase coherence after refining 24 grid maxima per sign (the earlier code refined the 3 best raw maxima and could miss the true off-grid translation on large frames, selecting a 180° hypothesis). The sync-frame count is exposed as `--sync-frames` (default 60; EXP-033/042 used 30).
- **Rejected in this phase** (kept for the record, measured in `COMPETING_ARCHITECTURES.md`): chroma-plane embedding and luma+chroma diversity (EXP-045), informed per-symbol gains (EXP-038), Watson-driven amplitude as a robustness method (EXP-032), periodic tile lattice (EXP-033), global temporal luma channel (exploration).
- **Visibility is controlled by proxy, not by α**: the same α gives mean Watson D 2.2–9.9 across seven sources (EXP-042); no human result exists. The human-test generator (`experiments/human_test/make_kit.py`) was updated with the candidate levels (including pilots-only) and is the deliverable; the owner's video is not to be shown to participants.
- **Known unhandled cases**: audio time-scale changes (any), projective distortions beyond ~3 % keystone (not tested), time-varying zoom, picture-in-picture below ≈ 0.6× (2/4 in EXP-035), `mirror + 0.75× + CRF 33` with weak pilots, noise-like audio hosts at low level, both channels destroyed.

## Revision 5 additions (lab-hardening phase 3, SPEC_VERSION unchanged = 1; payload, FEC, layout derivation, DCT positions, pilot signal definition and key derivation are **unchanged**)
- **Audio time-scale tolerant synchronisation** (`audio_rate.py`, EXP-047; opt-in `detect --audio --audio-rate-scan`): a joint (start lag, time-scale) search for received audio that was retimed by plain resampling, |ε| ≤ 1.5·10⁻³ (grid step 3·10⁻⁵, refinement 10⁻⁵). Embedding is unchanged. Retimed cells 209/252 vs 0/252 for the fixed-lag detector; 0/84 false detections; ε recovered to ≤ 1.2·10⁻⁵. Not covered: larger errors, real speed edits, pitch-preserving tempo changes; lag window ±2 s. Blind acceptance by either route is two CRC tests.
- **Pilot route fallback** (`cli.detect(..., geometry=True)`): if the pilot route does not decode, the ordinary rescale-to-canvas route is tried and the result field `route` says which one decided (a pure 0.4× downscale puts the upper pilots beyond Nyquist while the plain decode still reads the payload, exploration `scale_boundary`). Acceptance by either route is two tests; the closed-set α applies per route.
- **Recommended pilot configuration** (EXP-043, held-out): K = 12 pilots, amplitude 0.6 luma levels, band (0.075, 0.26) cycles/px; core closed-set recovery 124/132 (94 %, old estimator) at Watson D +23 % and file size +5 % over the unpiloted marker; no cheaper arm reached 90 %. Pilots remain **optional** (`--pilots 0.6`); they cost visibility proxy and size, and `mirror + 0.75× + CRF 33`, low-resolution short clips and Ken-Burns zoom stay weak.
- **Known unhandled cases (updated)**: audio time-scale errors above 0.15 % and any pitch-preserving tempo edit; projective distortions beyond ≈ 3 % keystone (not tested); time-varying zoom; picture-in-picture below ≈ 0.6×; noise-like audio hosts at fixed low levels (use `--audio-db auto`); every visibility / audibility statement is a proxy.
