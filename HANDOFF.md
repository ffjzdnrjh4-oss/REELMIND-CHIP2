# HANDOFF — REELMIND CHIP (updated 2026-12-12)

Read this first when resuming. Do not reload all skills; load only the one needed for the step (`reelmind-master` routing table says which). Do not re-read papers already registered (UP-001..012, META-001..009) without a concrete question.

## Where work stopped
- Branch `claude/reelmind-chip-research-*` (from `origin/main` `c265f4a`): prototype (video + audio markers, FEC, autotune, alignment search, registry, CLI), EXP-001..026, docs. Not merged; no PR opened (not requested).
- Separate branch `claude/reelmind-live-*` = REELMIND LIVE monitoring panel, **PR #1 open** (CI: no workflow triggered; unrelated to research). No more monitoring work planned.
- The literature-scan agent was stopped by the user; primary sources were read directly instead (META-010/011, WM-001/002 in the register).
- Night-mode work 2026-12-12 (about 5 h): EXP-002 analysed; EXP-003..026; see `docs/FINAL_REPORT_2026-12-12.md` for the summary. Next step: see "Next".

## Evidence gates (honest status)
H0 encoded VERIFIED · H1 survives PARTIAL (generic ffmpeg re-encodes only) · H2 independent decode PARTIAL (own decoder) · **H3 platform ingestion NOT TESTED · H4 effect NOT TESTED · H5 repeatability NOT TESTED**.

## Studied so far
- Repo audit: `docs/PROJECT_RESEARCH_AUDIT.md` (main had only skills/docs, no code/tests/experiments; skill validator + CI were failing — fixed in `59b3564`).
- Existing literature base (not re-read): 12 papers + 9 Meta sources in `research/SOURCE_REGISTER.md`; conclusion: nothing shows a creator-embedded hidden marker steers Instagram ranking.
- Uploaded video (not in repo): 38.8 s, 1280x720, 30 fps, H.264 3.1 Mbps, AAC stereo, 9 scene cuts, dark monochrome kinetic typography, SHA-256 prefix `cc81f9d97e96230f`. Upload path is session-ephemeral (`/root/.claude/uploads/...`); the user must re-supply it.
- **Sources opened 2026-12-12 (main agent, 3 pages, `research/SOURCE_REGISTER.md` META-010, META-011, WM-001):**
  - Meta (Feb 2024, modified Apr 2025): reads C2PA/IPTC "AI generated" markers on **images** to **label** AI content; says it cannot yet detect such signals in other companies' **video/audio**; admits invisible markers can be stripped. Labelling only — nothing about ranking or custom creator markers.
  - Instagram creators blog: eligibility includes "no visible watermarks"; duplicates are detected by **audio+visual matching** and only the original is recommended. Nothing about invisible markers/metadata as ranking input.
  - Video Seal (arXiv 2412.09492): published neural baseline (96 bit, PSNR 48 dB on SA-V, combined-transform bit acc. 0.73). Authors warn PSNR/SSIM/VMAF do not capture video artifacts. Not comparable to EXP-001; not installed or run.
  - **Net: no documented H3 path found.** The only documented marker-reading is C2PA/IPTC AI-provenance for images. H3 stays NOT TESTED and may not be observable from outside; it could only show up indirectly through H4.
  - Not done: later (2025-26) Meta announcements were not searched; Pixel Seal (arXiv 2512.16874) is an unopened lead; Video Seal repo licence/weights terms not read.

## Built (`reelmind_chip/`, 57 tests pass: `python3 -m pytest -q tests`)
payload (48-bit, CRC-16) · spec/layout (key-derived) · DCT · embedder (SS, QIM) · **independent** detector (+crop alignment search) · video_io (ffprobe/ffmpeg pipes) · transforms (10 ffmpeg transforms) · metrics (PSNR/SSIM via ffmpeg) · **fec** (rate-1/2 K=7 soft Viterbi, vectorised + reference) · **pipeline** (multi-variant decode) · **signature** (visual DCT hash + audio fingerprint) · **cli** (`embed [--audio-db] | detect [--align --canvas --audio] | preflight | autotune`; key via --key-file/REELMIND_KEY) · **tune** (preflight autotune, ladders) · **registry** (offset-tolerant nearest-neighbour id matcher) · **audio_marker** (DSSS audio channel) · `spec.BANDS`/`Params.band`. Specification (incl. revision 2): `docs/MARKER_SPECIFICATION.md`.

## Experiments and results (all local H0-H2; H3-H5 NOT TESTED; each has config.json pre-registered, REPORT.md)
- **EXP-001** SS vs QIM, 10 transforms: SS alpha=8 16/16 everywhere; QIM fails on rescale+recompress. (`docs/VALIDATION_REPORT.md`)
- **EXP-002** operating point: dev selection (alpha=5) did NOT generalise (4/16 at CRF33) - segments differ a lot; no ECC was the main weakness; QIM failure caused by rescale+recompress (H_O3 supported).
- **EXP-003** soft-decision rate-1/2 K=7 convolutional FEC: **supported** (paired McNemar p=1e-5 at alpha 5); inverse-energy weighted detection **not supported** (not adopted).
- **EXP-004** mask floor 0 vs 0.35: same robustness, better SSIM_Y (0.976 vs 0.960 at alpha 8); size overhead (+30-48%) is NOT due to flat blocks.
- **EXP-005** content/canvas generalisation (alpha 8, FEC, floor 0): real footage variants incl. 9:16 1080x1920 with 2/3 downscale 12/12; testsrc2 8/12; **gradients 0/12 (floor 0 leaves smooth content unmarked)**; cellauto 4/12. H_G1 not supported (5/8).
- **EXP-006** floor sweep: floor necessary not sufficient for smooth content (gradients 6/12 at 0.35, 0 below, size 3.9x); real_dark fine at 0.05-0.35. Floor must be content-adaptive.
- **EXP-007** ABR 9:16 delivery profiles: 8/8 at 720x1280@1500k/800k and 540x960@800k; 0/8 at 360x640@400k (scale and bitrate confounded). Disclosed prereg arithmetic error (n=8, not 16) in its REPORT.
- **EXP-008** content signature: visual and audio AUC 1.0 over 12 segments under 6/4 transforms (one video, coarse); a hashed id is NOT stable -> id is a registry key + nearest-neighbour match.
- **EXP-009** null Monte-Carlo of FEC+CRC16+version rule: 9 false detections in 2e7 Gaussian-null trials (4.5e-7; nominal 2^-20 = 9.5e-7). Multiplicity matters for alignment search (K=576 -> ~2.6e-4).
- **EXP-010** scale vs bitrate: bitrate-dominated (360w@1500k 8/8 at alpha 8; 720w@400k 1/8 at alpha 8, 8/8 at alpha 12; 540w and 360w at 400k fail). My Nyquist-aliasing prediction was wrong.
- **EXP-011** preflight autotune (`tune.py`): setting chosen on excerpt A, tested on disjoint excerpt B through other transforms: 98.7 % held-out exact on markable units vs 88.2 % for fixed alpha 8; 5/24 units labelled unsafe (gradients, one cellauto) and fixed alpha 8 recovered 1/20 there. The gain is entirely cellauto; margin rung unnecessary (H_T2 not supported).
- **EXP-012** geometry: signed crop/pad alignment search with FEC 84/84 (offsets up to 21 px), no search 1/60; ANY scale mismatch >= 0.3 % -> 0/12, so the delivered resolution must be known exactly (rescale to the canonical canvas). Search cost ~20 s per 720p file.
- **EXP-013** clip duration: at 400 kbit/s, recovery rises with length (720w 4/8 -> 7/8 -> 8/8 for 3/6/12 s; 540w 3/8 -> 5/8 -> 8/8; 360w 0/8 -> 0/8 -> 6/8). The 3-s boundary statements of EXP-007/010 are conservative; z grows ~sqrt(frames). Segment variation is large (EXP-010 1/8 vs EXP-013 4/8 for the same 3-s profile).
- **EXP-014** strength on 12-s clips: alpha 6 8/8 on 720w@800k, 720w@400k and 540w@400k; alpha 5 8/8/6-of-8; alpha 4 fails only at 540w@400k (0/8). PSNR_Y 47-49 dB, SSIM_Y 0.990-0.993, size +7..17% (vs alpha 8 on 3-s clips ~45 dB, +30%). Strength needed depends on clip length and harshest profile.
- **EXP-015** autotune on 12-s clips (ladder from alpha 4): chose alpha 4 on real content (SSIM_Y 0.990) but held-out crf36 failed 0/3 per content (preflight lacked a profile that harsh): autotune is only as protective as the harshest preflight profile; 33/48 pooled for both arms. Gradients rescued at 12 s by alpha 8 / floor 0.35 (9/12, size 3x).
- **EXP-016** autotune with crf36 in the preflight list: chosen alpha 4-6 on real content (SSIM_Y 0.987 vs 0.980, size 1.19 vs 1.30), all milder held-out transforms 18/18, but crf38 (harsher than the list) 2/9 vs 6/9 for fixed alpha 8: autotune trades margin for visual quality exactly up to the harshest listed profile.
- **EXP-017/018/019** frequency band: at equal energy fewer positions survive starved bitrates much better (n_pos 3-4: 8/8 at 540w@400k vs 2/8 for n_pos 10, equal PSNR/SSIM); lower bands are more robust still but more visible by an analytic proxy (very-low band decodes 0/32 despite high |z| = host interference); at equal proxy visibility **mid band n_pos 2-3, alpha 11-14** recovers 26/36 and 22/36 vs 13/36 for n_pos 10 / alpha 8 (3 contents, 3-s, 400k/crf38 profiles). CLI: `--n-pos`, `--band`. mean|z| is not a safe recoverability proxy.
- **EXP-020** band choice on landscape/synthetic content (equal proxy V): mid n2 46/60 vs n10 44/60 (n3 39/60); gain is mainly quality/size (PSNR_Y +1.1..1.4 dB, size 1.81x vs 2.15x), robustness about equal under CRF; cellauto unaffected. Not monotonic in n_pos; n2 recommended, n3 not.
- **EXP-021** 12-s clips at V_rel 0.5 / 0.35: n_pos 2 NOT better than n_pos 10 (10/24 vs 12/24 at 0.5); both ~1/24 at 0.35. The n_pos-2 advantage holds only for short clips at V_rel ~1 under starved delivery (EXP-019); lower usable strength bound ~ half the reference proxy visibility. **EXP-022**: registry nearest-neighbour matching 216/216 closed set, 215/216 open-set rejection (in-sample, one video).
- **EXP-023/025** audio-channel SS marker (`audio_marker.py`, 500-4000 Hz, 0.09 s/symbol, FEC, preamble sync): 9/9 at -12..-20 dB on aac48k/24k+22k/mp3/16k resample/volume/trim; corrected sweep (EXP-025, after disclosed host-clipping flaw in EXP-023/024): -26 dB (SNR 27.5 dB) 8/9 on all, cliff between -26 and -30 dB. Audibility untested; replaced audio removes the marker.
- **EXP-026** multimodal (same id in video + audio, CLI `embed --audio-db`, `detect --audio`): audio rescues starved video (S2 360w@400k: video 3/6, audio 5/6), video survives audio replacement (S4 6/6, audio 0/6); both fail together when video starved AND audio replaced (S5 3/6). No id disagreement.
- **EXP-027** rounded ladder sizes (480x854, 480x850) decode 8/8: a whole-frame rescale to a ladder size of any aspect is undone by rescaling to the canonical canvas, so EXP-012's scale mismatch only concerns UNKNOWN scale (zoom, scale+crop/pad). 352x626 @crf23 fails 0/8 (resolution/starvation). My H_G1/H_G3 logic was wrong (disclosed in the report).
- **EXP-028** temporal mode: pn (per-frame sign) 21/24 vs static 17/24 on starved/CRF36 profiles (n=8/cell, not decisive), but pn 3/8 vs static 8/8 under 24-fps conversion and +6.5% size; visibility benefit untested -> static stays default.
Controls so far: 0 false detections in all unmarked/wrong-key decodes (largest n: 1408; Wilson upper bounds 0.3-7 %; CRC-16 theory 2^-16 per decode).

## Candidate operating points (one source video; NOT platform claims; imperceptibility unverified: no human test, no VMAF)
- Video SS + FEC (rate 1/2 K=7 soft Viterbi), equal-weight blind detector, floor 0.05 (0.35 for smooth content; gradients need 12-s clips + alpha 8 / 0.35 at ~3x size).
- 3-s clips / short-delivery stress: alpha 8, n_pos 10 (EXP-001..005) or **mid band n_pos 2-3 at alpha 11-14 (equal proxy visibility; EXP-019/020)**.
- 12-s clips: alpha 5-6, n_pos 10 survives 720w/540w@400k (EXP-013/014); alpha 4-6 chosen by `tune.autotune --long` with the harshest listed profile (EXP-015/016). Below about half the proxy visibility of alpha 8 nothing works (EXP-021).
- Audio channel: DSSS -26 dB (host-to-watermark SNR 27.5 dB), >= 10.4 s of audio (EXP-025); same id in both channels (EXP-026).
- Geometry: block-grid alignment search covers crop/pad up to ~21 px; any scale mismatch >= 0.3 % is fatal, so rescale to the exact marked canvas (EXP-012).

## Decisions and reasons
- Primary local candidate: B1 SS+FEC (measured, paired). QIM needs delta>=32-40 for similar robustness at worse SSIM; dropped for now.
- Do not use inverse-energy weighting (EXP-003). Floor must be adaptive (EXP-005/006).
- No new dependencies installed. Docs in `docs/`, `research/`, `experiments/`. LIVE monitoring work is paused by user decision (branch claude/reelmind-live-179704315011904, saved).

## Known gaps / risks
Imperceptibility unverified (no human test, VMAF absent; analytic proxy only) | generic transforms != Instagram | one real source video (+ synthetics) | rotation/mirror/perspective/screen-record, translation combined with scaling not handled; scale mismatch >= 0.3 % fatal | FEC cliff behaviour | smooth/noisy content unsafe | audio marker lost when audio is replaced and needs >= 10.4 s; stereo/more channels only lightly tested | registry/signature calibrated on 12 segments of one video | autotune only protects up to the harshest listed profile | H4 needs very large samples (`docs/EXPERIMENT_PROTOCOL.md` s4) | platform tests need user's authorised account + official Insights.

## Next (ordered by value)
1. **User decision needed:** run the platform pilot P1 (`docs/PLATFORM_PILOT_PROTOCOL.md`) on the user's own test account - only that tells whether the marker survives Instagram's real delivery. Requires explicit permission; nothing was published or sent.
2. Imperceptibility: a blinded human test or at least VMAF (libvmaf not installed; needs user approval to add) before trusting any alpha/n_pos choice.
3. Replicate the main design rules on more source videos (everything is one video) and validate the visibility proxy.
4. Geometry remainder: scale+translation, tile-wise local alignment, rotation.
5. Forecaster (`docs/FORECASTER_SPEC.md`) only after real analytics exist; must output calibrated intervals and never promise views.
6. Optional literature comparison with Video Seal/Pixel Seal needs torch + weights (provenance/licence review and approval first).
Docs: `RESEARCH_EVIDENCE_REPORT.md`, `REELMIND_CHIP_ARCHITECTURE.md`, `RECOMMENDATION_EFFECT_REPORT.md` (H3-H5: no data), `PLATFORM_PILOT_PROTOCOL.md`, `FORECASTER_SPEC.md`, `FINAL_REPORT_2026-12-12.md`.

## Resume commands
`python3 -m pytest -q tests` (57 pass) · `cd experiments/EXP-001-marker-ss-vs-qim && python3 run.py dev|test --src <video> [--ops '{"ss":8,"qim":24}']` · `python3 analyze.py dev|test`. Tools verified: ffmpeg 6.1.1 (x264/x265, psnr/ssim), Python 3.13, numpy, pandas, pytest; 4 CPUs, no GPU.
