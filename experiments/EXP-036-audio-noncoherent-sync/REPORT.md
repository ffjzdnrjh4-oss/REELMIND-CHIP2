# EXP-036 — whole-layout non-coherent sync for the audio marker (v2)

Evidence scope: local lab, H0–H2 with our own detector, generic ffmpeg transforms (not Instagram's pipeline). **H3–H5 NOT TESTED.**
Audibility is judged only by unvalidated proxies (masking-threshold ratio, A-weighted SNR); **no human listening result exists**.

Data: `results.jsonl` (525 short-source decodes, 48 long-source decodes, 63 controls, 35 audibility rows), `results-table.md` (full tables), `summary.json`. Reproduce: `python3 run.py; python3 analyze.py`. Config and hypotheses were committed before the first run (one pre-run amendment: the `noncoherent` flag was split into `sync ∈ {preamble, coherent_m, noncoherent}`).

## Question
EXP-034 showed that nearly all low-level audio failures were *synchronisation* failures (the 8-symbol preamble peak is not found), not payload failures. EXP-036 adds a detector that searches the lag with a non-coherent sum over all 116 symbols (and repeat copies), and measures how much level can be removed.

## Result (pooled over 5 codec transforms × 7 sources = 35 cells per level, exact payload recovery)

| level (dB re local RMS) | preamble sync (EXP-034 detector) | all-symbol lag choice (`coherent_m`) | non-coherent sync (v2 default) |
|---|---|---|---|
| −38 | 29/35 | 29/35 | 30/35 |
| −44 | 15/35 | 15/35 | **30/35** |
| −50 | 8/35 | 8/35 | **26/35** |
| −56 | 0/35 | 0/35 | 13/35 |
| −62 | 0/35 | 0/35 | 9/35 |

- Paired exact McNemar (identical files): non-coherent vs preamble −44 dB 15:0 (p = 6e-5), −50 dB 18:0 (p = 8e-6), −56 dB 13:0, −62 dB 9:0. There is **no** file that the preamble detector decodes and the non-coherent one does not (0 exceptions at any level).
- Ablation (H_N8): choosing the lag by the all-symbol statistic alone (`coherent_m`) gives **zero** extra decodes over the preamble detector. All of the gain comes from adding the non-coherent candidates. The earlier hypothesis that "pick the best of the coherent peaks by total evidence" would help is falsified.
- Per source (non-coherent, codec panel): user_a, user_b, speech_a, speech_b, flite, tonal decode 5/5 at −44 dB; at −50 dB 5/5, 4/5, 3/5, 4/5, 5/5, 5/5. **The stationary pink-noise host fails 0/5 at every level ≤ −38 dB** (it is the weakest source, as pre-registered).
- Codec robustness at −44 dB for the six non-pink sources: all five codecs (AAC 128/64/32 kbit/s, MP3 64, Opus 24) and loudness normalisation, 6/7 pooled (the 7th is pink); noise at 20 dB SNR: 6/7; echo 6/7; phone-band AAC32 6/7; 0.7 s delay 6/7.
- **Limits, measured:** `room_mic` (reverberant acoustic-path proxy) 0/7 at −44 dB (6/7 at −38 dB); voice under music `bed_aac64` 1/7 at −44 dB (6/7 at −38); music at equal level (`bed0`) 5/7 at −44, music 6 dB louder (`bed6`) 3/7 at −44 and 0/7 at −50.
- Controls: 0 false detections in 63 control decodes (35 unmarked with the true key, 28 marked with a wrong key) for all three detectors. Wilson 95% upper bound 5.8 % per decode (the control set is small; the decision threshold itself is based on the CRC + version nibble, ≈ 2⁻²⁰ per candidate, times the number of candidates examined).
- Speed: median 2.3 s, p95 5.5 s per 14 s clip (vs 0.6 s for the preamble detector) on a heavily shared 4-CPU machine.

## Pre-registered hypotheses

| id | verdict | evidence |
|---|---|---|
| H_N1 | **supported** | 0 regressions at every level; gain +43 pp (−44 dB), +51 pp (−50 dB) |
| H_N2 | **NOT supported (as registered)** | pooled ≥ 90 % is never reached because the pink host is 0/5: best pooled value 86 % at −38 and −44 dB. Excluding the pink-noise host (post-hoc, 6 sources), −44 dB is 30/30 = 100 % and −50 dB is 26/30 = 87 % |
| H_N3 | supported | 0/63 false detections (small control set; the upper bound is wide) |
| H_N4 | **NOT supported** | on 32 s sources 1 copy and 3 copies reach the same 90 % level (−50 dB); the grid step (6 dB) was too coarse to resolve a predicted ~4.8 dB gain, so this is *inconclusive about the size of the effect*. Descriptive: where both decode with lag 0 the mean-|z| rose by a median ×1.47 (range 1.31–1.67, n = 9; the ideal signal gain is ×1.73) |
| H_N5 | supported (descriptive) | pink 0/5 |
| H_N6 | supported | bed0_aac64 5/7 at −44 dB; bed6 is a limit (0/7 at −50) |
| H_N7 | supported | median 2.3 s |
| H_N8 | answered | all gain from non-coherent candidates; the coherent all-symbol lag choice adds nothing |

## Interpretation
- The audio marker's level can be lowered by roughly **12–18 dB relative to v1** (EXP-034 pooled codec panel, v1 detector: 71 % at −26 dB, 14 % at −32 dB, 0 % at −38 dB; non-coherent sync decodes 100 % of the non-noise-like sources through every codec at −44 dB, and 87–100 % at −50 dB). The unvalidated proxies at −44 dB: 18 % of time–frequency cells above the masking threshold (−26 dB: 42 %), NMR p95 8 dB, A-weighted SNR 40 dB. **Whether this is inaudible is unknown; it needs the human ABX test (kit prepared, not run).**
- The gain is structural: failures were synchronisation failures. This is a detector-side improvement (no change to the embedded waveform, v1 files remain decodable), so it applies retroactively to any v1 audio.
- Hosts that are themselves broadband noise (pink noise, rain, wind, crowd) remain hard; level must be chosen per host (closed-loop autotune, not yet implemented) or fall back to −32 dB (pink 2/5 at −32 dB in EXP-034).
- Acoustic re-recording (reverb) and loud music beds are the main open audio limits; time-scale changes (atempo) were already shown to break sync in EXP-034.

## Limits and honest caveats
- 7 sources (5 distinct recordings + 2 synthetic hosts), 14 s excerpts; the long-source test has 2 sources × 3 transforms.
- Codec transforms are ffmpeg encoders, not Instagram's audio pipeline.
- Controls: 63 decodes only.
- Per-level cells are not independent (same 7 sources reused across codecs); the paired McNemar p-values treat cells as independent and therefore overstate significance. The direction (0 regressions in 175 paired cells) is more informative than the p-values.
- The `user_*` hosts come from the user's own video (session-local, never committed).
