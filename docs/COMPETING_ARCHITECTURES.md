# COMPETING ARCHITECTURES — measured comparison (lab phase, H0–H2 only)

**Scope.** Every number below is a local lab result obtained with our own detectors, generic ffmpeg transforms and (for two rounds) two independent clean-room decoders. **H3 (platform ingestion), H4 (controlled recommendation effect) and H5 (repeatability) are NOT TESTED.** No documented path exists by which Instagram reads a user-supplied marker (META-010/011). Visibility and audibility are judged only by unvalidated proxies (Watson-style D, PSNR/SSIM, masking-threshold ratio); **no human test has been run** (the kit in `experiments/human_test/` exists, the participants do not). A row's "decision" is an engineering decision about the lab prototype, not a platform claim.

Status words: **adopted** = default in the prototype; **optional** = implemented, off by default, cost disclosed; **rejected** = measured and not worth keeping; **not tested** = no measurement exists.

## 1. Video channel

| id | architecture | measured outcome (experiment) | cost / limit | decision |
|---|---|---|---|---|
| V1 | **Spatial spread spectrum in the 8×8 block-DCT domain, luma only, block-activity gain, 10 key-derived positions, 48-bit payload (4 ver + 28 id + CRC-16), rate-½ K=7 convolutional FEC with soft Viterbi** | EXP-001 (16 held-out cells/transform): 16/16 exact on 10 transforms incl. CRF 33, scale 0.75, 24 fps, crop+grid search. EXP-003: FEC gain McNemar p = 1e-5. EXP-029 (4 sources, 7 delivery transforms): α8 69/70, α6 64/70 after excluding the corrupted `cockatoo@5/@10` excerpts (the uncorrected table says 81/84 and 74/84; see `experiments/ERRATA-cockatoo-seek.md`; clean re-runs pending). EXP-035: 48/48 on 12 non-geometric edits (captions, grade, blur/sharpen/denoise/grain, ×1.25/×0.5 speed, cuts, 55 %-unmarked timeline, double transcode) | α8 costs ×2.0–2.3 file size at CRF-18 export and Watson D 4.7–4.9 (EXP-032/037/038); the earlier "+7…+40 %" was for α5–6 on 12-s clips. Fails without geometry sync under rotation / mirror / unknown scale / crop-zoom / PiP (0/12, EXP-035; 0/53, EXP-033) | **adopted** (base layer) |
| V2 | Dithered QIM (4 positions) | EXP-001: 16/16 on 8 of 10 transforms, **8/16 at CRF 33, 0/16 on scale+24 fps+CRF 28** | smaller size (+24 %) and higher PSNR (43.2 dB) but collapses under combined transforms; cause unexplained | **rejected** |
| V3 | Closed-set (codebook) detection with a per-file null σ from decoy-key decodes, N = 1000, α = 0.001 | EXP-030/031: blind 59/72 → closed-set 71/72 on harsh cells; false alarms 1/1764 null decodes; unmarked-with-true-key 0/36. EXP-032: closed-set moves the usable point from α8 to α4.5 (≈ −35 % Watson D, −24 % size) at equal harsh recovery | needs a registry of candidate ids; video null scale varies 1.2–6.1 per file, so a global null fails (24/252 false alarms) | **adopted where a registry exists**; blind decoder remains the default for unknown ids |
| V4 | Watson-JND driven per-coefficient amplitude | EXP-032: equalises measured D across sources (max/min 1.30 vs 4.19) but **no robustness gain at matched D** (CI of the logistic coefficient [−2.88, 0.43]); detector weighting by the mask did not help (p = 0.34) | D is an unvalidated proxy | **rejected** as a robustness method; D kept as a visibility-control proxy |
| V5 | Informed (host-aware) per-symbol gains, equal energy | EXP-038: no harsh-cell SER gain (+7.5 % worse, p = 0.29); mild cells −59 % SER post-hoc only; no cost | ceiling effect: every arm recovers every harsh cell by closed-set | **rejected** (negative result, registered claim not supported) |
| V6 | Periodic tile layout + autocorrelation lattice for geometry | EXP-033: 20/53 core, un-transformed 4/6 (base 6/6) | lowers baseline robustness | **rejected** |
| V7 | **Key-derived pilot constellation (K sinusoids, temporal-mean FFT peaks → matching → 2×2 matrix incl. rotation/scale/mirror → resample → ordinary decoder)** | EXP-033: core 9 transforms (hflip, rot90/180, rot +2/−5°, 0.8× pad, 1.25× zoom, 9:16 crop, screen-record chain) base 0/53 → pilot1.5 K12 **53/53 closed-set**. EXP-035: crop-zoom / bg-blur 9:16 / PiP 0.63: 0/12 → 10/12. EXP-037 cost frontier: **K12 α0.6 core 53/53 at ΔD +25 %, Δsize +11 %** vs α1.5 +140 % / +39 %; K≥12 is needed (K8 ≤ 70 %, K6 28–34 %) | Pilot cost is real. Weak spots: `mirror + scale 0.75 + CRF 33` (K12_a0.6 2/6), `scale 0.6` (pilots beyond Nyquist), Ken-Burns zoom (mis-estimated), PiP small area (2/4) | **optional** (geometry arm); K12_a0.6 is the candidate configuration pending EXP-042/043 replication and a human test |
| V8 | Temporal luma offset channel (global ±d per frame, geometry-invariant by construction) | exploration `temporal_luma`: embedding survives the codec (corr 0.9996) but host drift makes chip error 0.17–0.40 at d = 1.0 on the user clip | would need host-drift removal; not pre-registered | **rejected** (not promising) |
| V10 | Chroma-plane spread spectrum (U and V, 4:2:0) and luma+chroma diversity (EXP-045) | 6 clips × 8 arms × 6 transforms: best chroma arm among C1.5..C6 16/24 (67 %) on delivery transforms vs luma L8 24/24 at the same smoothed ΔE (C3 7/24); a chroma arm reaches 24/24 only at C12 (smoothed ΔE 2.66 vs 0.65 for L8); greyscale deletes it (0/6); diversity L4.5+C3 22/24 = L4.5 22/24 at higher ΔE; 0/144 control acceptances | proxy-based (ΔE, unvalidated across colour directions); 6 clips, 432p–576p | **rejected** (H_C1 falsified, H_C2 not supported) |
| V9 | Neural watermarking (Video Seal / Pixel Seal) | literature only (WM-001, Video Seal paper read in full): 96 bit, PSNR 48 dB, combined-transform bit accuracy 0.73 on SA-V; **not comparable** to our exact-recovery metric | needs torch + weights; provenance / licence review and user approval not given | **not tested** |

## 2. Audio channel

| id | architecture | measured outcome | cost / limit | decision |
|---|---|---|---|---|
| A1 | DSSS 500–4000 Hz bursts, 0.09 s/symbol, 8 preamble + 108 coded symbols (10.44 s), local-RMS envelope, v1 time-domain detector | EXP-025: workable at −26 dB; EXP-034: pooled over 5 codecs × 7 hosts 25/35 at −26 dB, 5/35 at −32 dB | audibility judged only by proxy | superseded by A2 |
| A2 | **Same embedding, detector v2: spectrum-whitened STFT matched filter** | EXP-034: −26 dB 35/35, −32 dB 32/35 (v1 5/35), −38 dB 20/35; McNemar −32 dB 27:0, p = 1.5e-8; 0 false detections in 63 controls | | **adopted** |
| A3 | Detector v2 + **non-coherent whole-layout sync** (+ repeats) | EXP-036: −44 dB 30/35 (preamble sync 15/35), −50 dB 26/35 (8/35), −56 dB 13/35; no file that preamble sync decodes and non-coherent misses | selection bias in the decoy null found later and fixed (`experiments/ERRATA-audio-null-selection.md`, ×1.18) | **adopted** |
| A4 | **Per-host level autotune** (`--audio-db auto`, margin 4 dB, floor −48 dB, refuses UNSUITABLE hosts) | EXP-040 (13 hosts, 7 held-out transforms): 94.5 % held-out recovery at mean −46.2 dB vs fixed −44 dB 75.8 %, fixed −40 dB 81.3 %, fixed −32 dB 100 % (≈14 dB louder). Noise-like hosts: 0 % at fixed −44, 100 % at autotune. Post-hoc floor −48 dB → 97.8 % (89/91) at mean −43.4 dB (**not validated out of sample**) | the weakest cell is noise-20-dB + AAC-64 (8/13); levels are proxy-judged, not heard | **adopted** (CLI option; fixed levels stay available) |
| A5 | Wide start-lag search (max 12 s) for trimmed multi-copy layouts | EXP-041b: an independent decoder recovered two trimmed files that the reference (±2 s lag) missed. EXP-044: trimmed cells 96/96 (wide) vs 0/96 (±2 s); untrimmed 68/84 for both; 0/56 false detections; time ×0.98 | part 2 saturated; layouts starting later than 12 s are not covered | **adopted** (`MAX_LAG_S = 12`) |
| A6 | Time-scale tolerance: joint (lag, time-scale) search `audio_rate.py` (per-symbol correlation curves + hypothesis grid |eps| <= 1.5e-3, resample-and-refine) | exploration `audio_tempo`: the fixed-lag detector decodes **only rate 1.0** (even 0.01 % fails 0/3). EXP-047 (7 hosts × 2 levels × 7 rates × 3 codecs): fixed 0/252 retimed cells, **rate scan 209/252 (83 %)** = 0.97 of its no-retime recovery; 0/84 false detections; eps estimated to 1.2e-5 (max); decode ×1.67 | plain resampling only, |eps| <= 0.15 %; larger speed edits and pitch-preserving tempo (WSOLA) not solved; the `pink` host fails at every rate | **optional** (`--audio-rate-scan`, off by default); A6 partly solved, the video marker still survives speed edits (EXP-035) |
| A7 | Echo hiding (one echo delay per coded bit, 0.83 / 1.33 ms; cepstral soft detector, **oracle sync**) | exploration `audio_echo_hiding`, 7 hosts × 4 codecs: exact recovery needs about −10…−14 dB (AAC 64 6/7 at −10.5 dB, 2/7 at −17 dB; MP3 64 4/7 at −10.5 dB; Opus 24 3/7 at best) versus −38…−50 dB for DSSS v2 through the same codecs | ~30 dB louder than DSSS even with perfect timing, no sync mechanism, audibility not assessed | **rejected** (one simple detector; phase coding / patchwork / frequency hopping not measured) |

## 3. Combined (multimodal) decoding

| id | architecture | measured outcome | decision |
|---|---|---|---|
| M1 | Maximal-ratio combining of the video and audio z vectors (`fusion.py`, `detect_joint`), selection-matched audio null | EXP-039b, 162 primary cells: blind exact video 45, audio 78, **fused 99**; closed-set video 111, audio 105, **fused 136**, union of the two single decoders 137. Rescues 5 (needed ≥ 10) → H_F1 NOT supported; video-absent control: fused 24 vs audio-only 26 (H_F4 NOT supported, 0 wrong-id). Decoy-pair acceptances 2/1296, 0/36 unmarked | **optional**; a post-hoc "any of three" rule gives 99/137 with no harm. EXP-039's harm from unmarked audio is fixed |
| M2 | Audio marker as survival insurance for the video marker at starved bitrate | EXP-026; EXP-035/039b | kept as a channel, not a joint-default |

## 4. Not marker architectures, not tested

| id | idea | status |
|---|---|---|
| S1 | Semantic content layer (topic, objects, speech, on-screen text) | not implemented; no tools installed |
| S2 | Multimodal fingerprint to supply the 28-bit id | signature/registry prototypes only (EXP-008/022: 216/216 identification, 215/216 rejection **on 12 segments of one video**) |
| S3 | C2PA / IPTC provenance metadata | documented by Meta only as an AI-generation *label* signal for images; no ranking use stated; **not applicable** to our goal without misdescribing real footage |

## 5. Selected prototype architecture (on measured results)

1. **Video base:** V1 (α chosen per source, not a fixed visual cost) with V3 closed-set detection when ids are known.
2. **Geometry:** V7 pilots as an **optional** arm, K12 α0.6 candidate; cost disclosed (D +25 %, size +11 % over the base). Not part of an "imperceptible" claim until a human test.
3. **Audio:** A2 + A3 detector, A4 autotune embedding; A5 per EXP-044.
4. **Combination:** M1 optional.
5. **Independent verification:** two blinded clean-room decoders (EXP-041, EXP-041b) recovered 28/28 video and 22/22 audio marked test files (the second implementer iterated on the same files; caveats in the reports) with 0/24 false detections on controls.

What would change this selection: a human test showing the V1 α-range visible on typical content (then a lower-energy, closed-set-only operating point becomes the default); any H3 evidence; a neural-watermark comparison under an approved environment.
