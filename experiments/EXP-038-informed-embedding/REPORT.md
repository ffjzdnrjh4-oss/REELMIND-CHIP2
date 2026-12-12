# EXP-038 — informed (host-aware) per-symbol gain embedding vs plain spread spectrum (NEGATIVE result for the registered claim)

Evidence scope: local lab H0–H2; visibility by unvalidated proxies; **H3–H5 NOT TESTED**.
Data: `results.jsonl` (+ `results_none.jsonl`, see amendment), `results-table.md`, `summary.json`. Reproduce: `python3 run.py; ONLY_TF=none python3 run.py; python3 analyze.py`.

## Idea
The embedder knows the host. A static host adds coherently over frames and leaks into the detector statistic (z of each coded symbol, host part `z_host`). `informed.py` gives symbol k the gain `g_k = clip(kappa − b_k·z_host_k/m, 0.4, 2.5)` (renormalised to mean g² = 1, i.e. **equal total energy**), so symbols the host works against get more energy. The literature scan expected the gain to vanish when codec noise dominates host interference.

## Design
6 clips × 3 s, α 6, arms plain6 / inf6 / plain8 (reference for "+2.5 dB energy"), 8 transforms (none, crf28/33/36, scale 0.75 + crf28, 24 fps + crf28, ABR 800k at ×0.667, ABR 400k at ×0.5), blind exact + closed-set (N = 1000, calibrated) + raw symbol error rate (SER; continuous and paired). Controls on unmarked masters. Pre-registered decision rule: adopt only if H_I1 and H_I3 hold.

## Amendment (disclosed)
The pre-registered `none` transform raised a `KeyError` in the first run (harness bug: `lab.PANEL` had no identity entry), so all 18 `none` cells (and the two `none` controls) came back as errors. An identity entry was added to `lab.PANEL`, the runner got an `ONLY_TF` switch, and exactly those cells were re-run (`results_none.jsonl`); `analyze.py` replaces the errored rows by the re-run rows. Nothing else was re-run or filtered.

## Results
| | plain6 | inf6 | plain8 |
|---|---|---|---|
| Watson D (mean of 6 clips) | 3.619 | 3.624 (+0.1 %) | 4.703 |
| PSNR_Y [dB] | 42.12 | 42.12 | 39.88 |
| size ratio | 1.928 | 1.927 (−0.1 %) | 2.253 |
| harsh cells (18: crf36, ABR×0.667, ABR×0.5): closed-set correct | 18 | 18 | 18 |
| harsh cells: mean raw SER | 0.0550 | 0.0592 | 0.0262 |

- Informed gains are small (0.58–1.35); the measured host leakage z_host (rms 2.8) is small relative to the signal scale m (≈ 46).
- **H_I1 NOT supported**: on the harsh cells inf6's SER is 7.5 % *higher* than plain6's (better in 2 cells, worse in 6, 10 ties; two-sided sign test p = 0.29).
- H_I2 NOT supported (18 vs 18 closed-set; ceiling: every arm recovers every harsh cell with the closed-set decoder, so this experiment had little room to show a closed-set gain).
- H_I3 supported (no visibility/size cost: the equal-energy renormalisation works). H_I4 supported (24/24 vs 24/24). H_I5 supported (0/12 control acceptances, 0/96 null-decoy acceptances).
- H_I6: plain8 (+2.5 dB energy) halves the harsh SER (0.026), so the codec-noise-limited regime does respond to energy; informed gains do not substitute for it.
- **Decision: informed embedding is NOT adopted.**

## Post-hoc observation (not pre-registered; do not over-read)
On the *mild* cells (none, crf28, crf33, scale 0.75, 24 fps; 30 cells) inf6 has a lower SER than plain6 (0.0071 vs 0.0173; better in 9, worse in 2 pairs). This matches the expectation (host interference matters when codec noise is low) but is irrelevant in practice because all those cells already decode.

## Limits
6 clips of 3 s, one run, a single α. The host z is computed from the unmarked source and used before an unknown codec; the per-symbol gain depends on the key-derived layout.
