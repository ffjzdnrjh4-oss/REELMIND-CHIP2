# EXP-043 — held-out replication of the low-amplitude pilot configuration (K12 amp 0.6) and a lower-energy frontier

**Evidence scope:** local lab (H0–H2) with our own detector and generic ffmpeg transforms; visibility only through unvalidated proxies (no human test); **H3–H5 NOT TESTED**. Pre-registered in `config.json` (committed before any pilot arm of this experiment was embedded). Data: `results.jsonl` (992 rows, 656 geometric decodes, 0 harness errors), `results-table.md`, `summary.json`. Reproduce: `python3 run.py --workers 3; python3 analyze.py`.

## Design
The 16 clips of EXP-042 (14 landscape from 7 sources that were **not** used to choose the candidate, plus 2 vertical derivatives), 3 s each, marker α 8 / n_pos 10 / FEC, export CRF 18. Four pilot arms plus a no-pilot base arm (visibility reference): K12_a0.6 (the EXP-037 candidate), K12_a0.45, K16_a0.45, K24_a0.35. Eleven geometric / delivery transforms (core set: 9 of them), decoded blind with `pipeline.decode_geometric` (60 sync frames) and closed-set identification (N = 1000, per-file null from 6 decoy keys). 256 unmarked decodes (+8 extra decoy keys each) as controls.

**Disclosure — estimator version.** This run used the pilot-translation estimator as it was before EXP-046 (`geometry.N_LOCAL_MAXIMA = 3`; refined only the 3 best raw integer-grid maxima). EXP-046 later showed that this ranking can pick the wrong translation hypothesis on large (1080p) frames. The classroom screen-record failures below (sync found, payload not recovered) are that defect. The numbers here are therefore a **lower bound** for the current default (`N_LOCAL_MAXIMA = 24`); EXP-046 repeats the K12_a0.6 arm on the same clips with both estimators.

## Results (core set, closed-set hit; Wilson 95 % CI)
| arm | pooled | landscape | vertical | mean Watson D | ΔD vs base | size × | Δsize | PSNR_Y |
|---|---|---|---|---|---|---|---|---|
| **K12_a0.6** | **124/132 (94 %, CI 88–97 %)** | 109/116 | 15/16 | 5.39 | **+23 %** | 1.47 | **+5 %** | 38.2 |
| K12_a0.45 | 114/132 (86 %) | 99/116 | 15/16 | 4.97 | +13 % | 1.43 | +3 % | 38.6 |
| K16_a0.45 | 118/132 (89 %) | 103/116 | 15/16 | 5.16 | +17 % | 1.45 | +4 % | 38.4 |
| K24_a0.35 | 109/132 (83 %) | 94/116 | 15/16 | 5.11 | +16 % | 1.44 | +4 % | 38.5 |

Base arm (α 8, no pilots): Watson D 4.40, size × 1.39, PSNR_Y 39.2 dB. Per-transform and per-source tables: `results-table.md`.

By transform (K12_a0.6): hflip, rot180, rot90, rot +2°, rot −5°, zoom 1.25: 16/16 each; crop 9:16 3/4; scale 0.8 + pad 13/16; screen-record chain 12/16; **rot 3° + 0.9× + CRF 30: 11/16; mirror + 0.75× + CRF 33: 6/16** (the two hard combined cases outside the core set).

## Hypotheses (pre-registered)
- **H_Q1 supported.** K12_a0.6 core closed-set 124/132 = 94 % (≥ 90 % required; falsified below 75 %). The EXP-037 value (53/53 on 6 clips of 4 other sources) replicates on held-out sources, with more failures (8) than the earlier sample showed.
- **H_Q2 supported.** Cost on the new sources: Watson D +23 % (≤ +40 %), size +5 % (≤ +15 %).
- **H_Q3 NOT supported.** None of the three cheaper arms reaches 90 % (86 %, 89 %, 83 %). K16_a0.45 (89 %) is close to the threshold at about −6 points of D, but not above it; the lower-energy frontier is therefore *not* free. More pilots at lower amplitude (K24_a0.35) is the worst arm.
- **H_Q4 (descriptive).** Hard combined cases: rot3_s0.9_crf30 — K12_a0.6 11/16, K12_a0.45 8/16, K16_a0.45 12/16, K24_a0.35 8/16; mirror_s0.75_crf33 — 6/16, 4/16, 5/16, 3/16. Pilots do not rescue `mirror + 0.75× + CRF 33` at any tested amplitude.
- **H_Q5 supported.** Controls: 256 unmarked decodes, 0 accepted; extra-decoy null accepts 0/384 (Wilson upper bound 0.60 %).
- **H_Q6 (descriptive) failure anatomy of K12_a0.6 (8 core failures):** `scale0.8_pad` (car@2, pbc@30, fruit916@5: sync not found), `screen_record` (pbc@5, pbc@30: sync not found; classroom@4 and @20: sync found but payload lost — the translation-ranking defect fixed after this run), `crop916` (bolt@18: sync not found). Most sync failures are on the two lowest-resolution sources (`car`, `pbc`), where the pilot SNR in a 3-s, small-frame clip is weakest.

## Decision (pre-registered rule)
H_Q1 and H_Q5 hold and H_Q3 fails, so the recommended geometry configuration is **K12 at amplitude 0.6** (D +23 %, size +5 % over the base arm). It stays an **optional** arm: it costs about a quarter more visibility proxy than the unpiloted marker and has known weak spots (mirror + downscale + heavy CRF; low-resolution short clips). No lower-energy arm replaces it. Whether even this cost is visible is unknown until a human test is run.

## Limits
3-s clips, generic ffmpeg edits (not any platform's pipeline), the same footage style as EXP-042 (public CC-BY demo clips), proxy visibility only, a candidate chosen on 6 clips and retested on 16 (the held-out test can still miss content classes absent from both). Old translation estimator (see disclosure).
