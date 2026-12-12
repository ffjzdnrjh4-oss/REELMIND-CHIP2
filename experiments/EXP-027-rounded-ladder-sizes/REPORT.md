# EXP-027 — rounded ladder sizes vs an off-ladder mismatch (design flaw found)

Local H0–H2 only; H3–H5 NOT TESTED. Pre-registered (`config.json`, committed before the run); one run (100 s). Portrait 1080×1920, 3-s clips, 2 contents × 4 trials = 8 files per cell, alpha 8 / n_pos 10 / floor 0.05 / FEC, full-frame bicubic rescale of the marked file to the listed size, H.264 CRF 23; the detector rescales the received file to the canonical 1080×1920 canvas.

## Results (exact recovery, mean |z|)
| delivered size | aspect error vs 9:16 | exact | mean z |
|---|---|---|---|
| 720×1280 (exact 9:16, control) | 0 | 8/8 | 16.6 |
| 480×854 | +0.08 % | 8/8 | 6.0 |
| 480×850 | −0.39 % | 8/8 | 5.9 |
| 352×626 | +0.04 % | **0/8** (BER 0.39) | 3.5 |
Controls: 0/16 unmarked, 0/32 wrong-key detections.

## Verdicts
- **H_G2 supported** (control 8/8). **H_G1 not supported** (480×854: 8/8, but 352×626: 0/8). **H_G3 not supported** (480×850 recovered 8/8).
- **The pre-registered logic of H_G1/H_G3 was wrong, and the experiment confounds two things.** Here the whole frame is rescaled non-uniformly and the detector rescales the *delivered* file to the *canonical* canvas using the delivered size it can read, which exactly inverts the delivery scaling regardless of aspect rounding (x factor and y factor are each undone separately). An aspect mismatch of 0.08 % or 0.39 % therefore is not a mismatch for the detector at all. EXP-012's fatal 0.3 % scale error concerns an *unknown* scale (platform zoom, scale+crop/pad with unknown geometry, wrong assumed canvas), not rounded ladder sizes of a whole-frame rescale. Rounded ladder sizes are harmless as long as the whole frame is delivered.
- The 352×626 failure is a resolution/starvation effect (3.07× downscale at CRF 23 in this run; EXP-010 saw 360×640 survive at CRF 15 and ABR 1500k and fail at 400k) — not an aspect effect. It was not isolated further here.

## Limits
Vertical/horizontal mismatch of an *unknown* kind (scale combined with crop or padding) remains untested. 3-s clips, one video, generic x264, n = 8 per cell.
