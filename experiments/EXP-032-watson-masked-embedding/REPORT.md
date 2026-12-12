# EXP-032 — Watson-JND-driven embedding amplitude vs block-activity gain, compared at equal measured visibility

Local lab result (H0-H2), objective visibility PROXIES only (Watson-style D from a table typed from memory of Cox et al.; no human data). 96 jobs: 12 clips (4 sources) x 8 conditions x 4 transforms; closed-set decoding N = 1000 with per-file null calibration (EXP-030/031).

## Results (`results-table.md`)
- **H_W2 supported.** Watson-driven amplitude equalises visibility across sources: max/min of the per-source mean Watson D is 1.30 at kappa = 1.1 versus 4.19 for the block-activity gain at alpha 6 (EXP-029 saw 2.8 at alpha 8). The same alpha gives 1.6 (cockatoo) to 7.2 (bikes); a fixed alpha is NOT a fixed visual cost.
- **H_W1 not supported.** Logistic model of the closed-set hit on harsh cells (crf36, abr_x0.5_400k): coefficient for Watson mode -1.50, 95% clip-cluster bootstrap CI [-2.88, 0.43] (includes 0; point estimate negative). At matched mean D the two embedders recover about the same: std alpha 6 (D 3.82) 24/24 vs Watson kappa 1.6 (D 3.83) 24/24; std alpha 3 (D 2.38) 14/24 vs Watson kappa 0.7 (D 2.26) 18/24; std alpha 4.5 (D 3.10) 22/24 vs kappa 1.1 (D 2.89) 23/24. No reliable gain.
- **H_W3: detector weighting does not help.** mask:1 vs equal 66 vs 70 /144 (p = 0.34); mask:-1 47/144 (p = 1.6e-6 worse). Not adopted.
- **H_W4 (sanity) failed**: at the mildest settings (alpha 3 / kappa 0.4) on scale75_crf28 blind exact is 4/12 and 2/12; the mildest settings are simply too weak, the pre-registered >= 80 % expectation was too optimistic.
- **Side result that matters:** closed-set identification shifts the usable operating point to lower visibility. Std alpha 4.5 (D 3.1, size 1.56x) already recovers 22/24 harsh cells by closed-set, whereas blind decoding needs alpha 8 (D 4.85, size 2.04x) for 21/24 (EXP-029). That is about 35 % lower Watson D and 24 % smaller files at equal harsh-cell recovery, conditional on the id list being known.

## Interpretation
Per-coefficient perceptual allocation changes where the energy goes but not how much survives per unit of measured distortion; robustness is governed by the codec's quantisation, which the Watson threshold does not model. What the experiment does show is that visibility should be controlled directly (target D per clip) instead of by a fixed alpha, and that visibility of the current marker is well above 1 Watson unit on every source at every setting that survives harsh delivery (D 2.3-4.9). Whether that is visible to people is the open question that needs the human test (see `experiments/human_test/`).

## Limits
Watson D is unvalidated; D means are pooled over 12 clips of 3 s from 4 sources; the logistic fit has few distinct D values per source; Watson mode was run only with n_pos 10 and amplitude cap 24.
