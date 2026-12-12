# EXP-005 — content and canvas generalisation (SS + FEC, mask floor 0)

Pre-registered (`config.json`), single run (`run.py`, 64 jobs, 349 s; `results.jsonl`, `summary.json`, `results-table.md`, `analyze.py`). Stage **H0–H2 local only**. 8 contents x 4 trials x alpha {6, 8}, 3 transforms each (12 decodes per cell). Four contents are derived from the user's single real video (dark, brightened, inverted, 9:16 portrait 1080x1920), four are synthetic ffmpeg sources (mandelbrot, testsrc2, gradients, cellauto).

| content (alpha 8) | exact /12 | notes |
|---|---|---|
| real_dark | 12 | PSNR_Y 41.9, SSIM 0.977, size 1.29x |
| real_bright | 12 | 43.1 dB, 0.981 |
| real_inverted | 12 | 41.9 dB, 0.977 |
| real_portrait (1080x1920, 2/3 downscale) | 12 | 44.6 dB, 0.984 |
| mandelbrot | 12 | 39.3 dB, 0.981 |
| testsrc2 | 8 | all fail at CRF36 (0/4) |
| gradients | **0** | PSNR_Y 57.4 dB -> almost nothing was embedded |
| cellauto | 4 | PSNR_Y 34.7 dB, size 5.96x; fails CRF33 and CRF36 |

alpha=6: dark 11, bright 9, inverted 10, mandelbrot 12, testsrc2 8, gradients 0, cellauto 4, portrait 10 (per cell in `results-table.md`).

- **H_G1 NOT SUPPORTED** (5 of 8 contents >= 11/12; required 6). Candidate does not generalise to all tested content.
- **H_G2** (SSIM_Y >= 0.95 at alpha 8): met for all contents — but this is a weak proxy and for gradients it is met only because almost nothing was embedded.
- Controls: 0 valid detections in 48 unmarked and 192 wrong-key decodes.

## Findings (observed) and causes (hypotheses, not yet tested)
1. All real-footage variants, including the 9:16 canvas with a 2/3 downscale, decode 12/12 at alpha=8. Observed.
2. **Design flaw: mask floor 0.0 leaves perfectly smooth content unmarked.** Gradients reach 57 dB PSNR_Y and decode 0/12. Hypothesis: block-activity gain std/6 ~ 0 on smooth gradients. EXP-004's benefit of floor 0 holds for dark content with text but is unsafe in general. A coverage rule (minimum marked fraction) or small non-zero floor is needed.
3. cellauto (binary high-frequency noise) is both expensive (5.96x size, 34.7 dB) and unrecoverable after CRF33; it is an extreme synthetic case, not representative; no fix pursued.
4. testsrc2 fails only at CRF36 (0/4 per alpha); cause not investigated.
5. Caveat: three of the "generalisation" contents are luminance edits of the same real clip.

Next: EXP-006 diagnoses (2) with floors 0.35/0.15/0.05 on the failing synthetic contents.
