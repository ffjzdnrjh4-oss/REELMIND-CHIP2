# EXP-006 — masking-floor diagnostic (smooth / structured content)

Pre-registered (`config.json`), single run (`run.py`, 36 jobs, 135 s; `results.jsonl`, `summary.json`, `results-table.md`, `analyze.py`). Stage **H0–H2 local only**. alpha=8, FEC, 3 contents x 3 floors x 4 trials, 3 transforms (12 decodes per cell). Contents built as in EXP-005.

| content | floor | exact /12 | crf33 | scale75+crf28 | crf36 | PSNR_Y | SSIM_Y | size× |
|---|---|---|---|---|---|---|---|---|
| gradients | 0.35 | 6 | 2/4 | 4/4 | 0/4 | 46.6 | 0.976 | 3.87 |
| gradients | 0.15 | 0 | 0/4 | 0/4 | 0/4 | 53.3 | 0.995 | 2.27 |
| gradients | 0.05 | 0 | 0/4 | 0/4 | 0/4 | 62.6 | 0.9995 | 0.97 |
| testsrc2 | 0.35 | 11 | 4/4 | 4/4 | 3/4 | 40.6 | 0.966 | 1.17 |
| testsrc2 | 0.15 | 9 | 4/4 | 4/4 | 1/4 | 41.3 | 0.981 | 1.16 |
| testsrc2 | 0.05 | 10 | 4/4 | 4/4 | 2/4 | 41.6 | 0.985 | 1.12 |
| real_dark | 0.35 | 12 | 4/4 | 4/4 | 4/4 | 41.0 | 0.961 | 1.32 |
| real_dark | 0.15 | 12 | 4/4 | 4/4 | 4/4 | 41.7 | 0.974 | 1.35 |
| real_dark | 0.05 | 12 | 4/4 | 4/4 | 4/4 | 41.9 | 0.977 | 1.30 |

- **H_D1 NOT SUPPORTED**: gradients at floor 0.35 decodes 6/12 (needed >= 11). The "gain collapse" explanation is therefore **incomplete**: a non-zero floor is necessary (0/12 below it) but not sufficient.
- **H_D2 (descriptive)**: gradients 6/12 (0.35), 0/12 (0.15), 0/12 (0.05) — monotone in floor. Marking smooth content strongly enough to survive CRF33 costs 3.9x file size at floor 0.35 (observed). Hypothesis (untested): H.264 quantises smooth gradients to flat bands, destroying low-amplitude signal; only a loud pattern survives.
- **H_D3 (descriptive)**: on real_dark floors 0.05–0.35 all give 12/12; SSIM_Y improves from 0.961 (0.35) to 0.977 (0.05) at the same recovery, size 1.30–1.35x. Floor 0.05 is a safe quality choice for this kind of content only.
- **H_D4 (descriptive)**: testsrc2 under CRF36: 3/4 (0.35), 1/4 (0.15), 2/4 (0.05): no clear dependence at n=4.
- Wrong-key decodes: 0 detections of 108.

## Consequence for the design
The floor cannot be a global constant: dark text-on-black footage tolerates 0.05, smooth gradients need >= 0.35 and are still marginal at CRF33. Capacity of the channel is content dependent (smooth areas carry little). Proposed (untested) spec change: content-adaptive floor/strength with a coverage criterion, plus a pre-flight "embeddability" check that reports expected recovery for the specific video before export. Smooth synthetic gradients are an extreme case; real footage tested so far (5 variants, 1 source) was fine.
