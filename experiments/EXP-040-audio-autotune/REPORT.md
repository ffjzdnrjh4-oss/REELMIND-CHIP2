# EXP-040 — audio marker level policy: fixed levels vs closed-loop per-host autotune (13 new hosts, held-out transforms)

Evidence scope: local lab H0–H2, own v2 detector, generic ffmpeg codecs; audibility only through **unvalidated** proxies (fraction of time-frequency cells above a masking threshold, NMR p95, A-weighted SNR), never as "inaudible"; **H3–H5 NOT TESTED**. Pre-registered in `config.json` (committed before the first run; one amendment before the first run moved fixed levels onto the 4 dB grid). Data: `results.jsonl` (1560 decodes = 13 hosts × 12 levels × 10 transforms, 65 control decodes, 0 errors), `results-table.md`. Reproduce: `python3 make_hosts.py; W=2 python3 run.py; python3 analyze.py`. Post-hoc: `posthoc_floor.py`.

## Design
13 hosts not used in EXP-034/036: **3 real** (user_c = the user's own video, speech_c, bbb_loop) and **10 synthetic** (4 TTS voices, babble, speech+pink noise, brown, white, crowd, synthetic music). Caveat: the synthetic hosts widen the range of statistics (stationary noise, babble, percussive) but are not independent real recordings. Every host was embedded at 12 levels (−64…−20 dB re local RMS) and pushed through 3 **panel** codecs (AAC 64 k, AAC 32 k, MP3 64 k; used by the autotune) and 7 **held-out** transforms never seen by the autotune (AAC 128 k, Opus 24 k, loudnorm+AAC 64 k, +20 dB-SNR noise+AAC 64 k, echo+AAC 64 k, telephone chain+AAC 32 k, 0.7 s delay). `audio_v2.autotune_level` picks L* = lowest level at which all panel codecs decode the exact id and sets level = L* + margin; policies were scored on the held-out cells only.

## Results (held-out recovery over 13 hosts × 7 transforms = 91 cells per policy)
| policy | held-out recovery | mean level | mean frac above mask | NMR p95 (dB) | A-wSNR (dB) |
|---|---|---|---|---|---|
| fixed −44 dB | 75.8 % | −44 | 0.21 | 5.2 | 35.8 |
| fixed −40 dB | 81.3 % | −40 | 0.25 | 9.2 | 31.8 |
| fixed −36 dB | 89.0 % | −36 | 0.30 | 13.2 | 27.8 |
| fixed −32 dB | 100 % | −32 | 0.35 | 17.2 | 23.8 |
| fixed −28 dB | 100 % | −28 | 0.40 | 21.2 | 19.8 |
| autotune, margin 0 | 71.4 % | −50.2 | 0.08 | −1.0 | 42.0 |
| **autotune, margin 4 dB** | **94.5 %** | **−46.2** | 0.12 | 3.0 | 38.0 |
| autotune, margin 8 dB | 96.7 % | −42.2 | 0.17 | 7.0 | 34.0 |
| oracle (uses the held-out results; unattainable) | 100 % | −44.0 | 0.17 | 5.2 | 35.8 |

Per host (L* from the panel; autotune+4 level; held-out recovery at fixed −44 / autotune+4): easy hosts need −64…−48 (brown −64, music_synth −64, flite_slt2 −60, user_c −56), while **noise-like hosts need much more** (crowd −36, speech_noise −40, white −32; fixed −44 recovers **0 %** of crowd and white and 0 % of speech_noise, autotune+4 recovers 100 % of all three). Monotonicity: 0 of 8580 (host, transform, level-pair) comparisons were non-monotone (a higher level never failed where a lower one decoded).

Controls: 65 decodes (39 unmarked with the true key, 26 marked with a wrong key): **0 false detections** (Wilson upper bound 5.6 %).

## Pre-registered hypotheses
- **H_T1 supported** — autotune+4 held-out 94.5 % (≥ 90 %), +18.7 pp over fixed −44 dB (≥ +10 pp).
- **H_T2 supported** — mean level −46.2 dB (≤ −40); held-out 94.5 % vs 81.3 % for fixed −40.
- **H_T3 supported** — noise-like hosts: fixed −44 recovers 40 % of their held-out cells (< 50 %); autotune gives brown −60 dB / 86 %, white −28 / 100 %, crowd −32 / 100 %, speech_noise −36 / 100 %, babble −44 / 100 %.
- **H_T4 supported** — margin 0 loses 23 pp relative to margin 4 (a margin is needed for conditions the tuner did not see).
- **H_T5 supported** — 0 false detections.
- **H_T6** descriptive — 0 non-monotone pairs.

## Honest caveats
1. The recovery/loudness trade-off is real and unavoidable: fixed −32 dB recovers 100 % of held-out cells but is on average **14 dB louder** than autotune+4 (proxy A-wSNR 23.8 vs 38.0 dB). Which point is acceptable is a **human-listening question that has not been answered** (kit: `experiments/human_test`); the proxies are not validated.
2. Autotune+4 is weakest under added channel noise: `noise20_aac64` 8/13 (fixed −40: 11/13, fixed −44: 9/13), because quiet levels (−56…−60 dB for brown, music_synth, flite_slt2) have no headroom against extra noise. **Post-hoc** (`posthoc_floor.py`, one parameter, same data, NOT validated): a minimum level of −48 dB raises held-out recovery from 94.5 % to 97.8 % (89/91) at a mean level of −43.4 dB (+2.8 dB); −44 dB gives 98.9 % at −41.2 dB.
3. Only 3 of 13 hosts are real; the 14-s excerpts are short, and autotune uses the same detector it is judged by.
4. The panel codecs are generic; a platform's audio pipeline is unknown (H3).

## Decision (pre-registered rule: H_T1 and H_T5 hold → CLI default `auto`)
`embed --audio-db auto` is implemented: closed-loop search on the first 14 s of the (channel-mixed) audio, margin 4 dB, **refuses** to mark an UNSUITABLE host (no level up to −20 dB survives the panel) instead of marking at an arbitrary level, and applies the post-hoc −48 dB floor (labelled as post-hoc; override by giving a fixed `--audio-db`). Tests: `tests/test_cli.py::test_embed_audio_db_auto_*`. A fixed `--audio-db` remains available. No audibility claim is made for any level.
