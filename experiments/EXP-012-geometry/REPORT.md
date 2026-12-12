# EXP-012 — geometry: crop/pad translation and scale-mismatch sensitivity

Local H0–H2 only; H3–H5 NOT TESTED. Pre-registered (`config.json`) and committed before the run; one run (1246 s). 1280×720 marked clips (alpha 8, floor 0.05, FEC), 12 files (3 contents × 4 trials), top/left crop or pad with H.264 CRF 28.

## Results
| transform | with signed alignment search | no search (phase 0, shift 0) |
|---|---|---|
| crop 3×5 | 12/12 | 0/12 |
| crop 8×8 | 12/12 | 0/12 |
| crop 13×2 | 12/12 | 0/12 |
| crop 21×17 | 12/12 | 0/12 |
| pad 5×3 | 12/12 | 1/12 |
| pad 16×16 | 12/12 | 0/12 |
| pad 20×11 | 12/12 | 0/12 |
| **pooled** | **84/84 (Wilson 0.956–1.0)** | 1/60 on the six non-block-aligned (even crop 8×8 and pad 16×16 fail because the layout shifts by whole blocks) |

Scale mismatch (marked file CRF 28, decoded after rescale to W(1+ε)×H(1+ε), even sizes, no search): ε = 0 → 12/12; **every non-zero ε tested (±0.25 %, ±0.5 %, ±1 %, ±2 %) → 0/12**. The achieved sizes for ε=+0.25 % are 1284×722 (≈0.3 %).

Controls: 0/84 wrong-key decodes through the search, 0/18 unmarked decodes through the search.

## Verdicts
- **H_A1 supported** (84/84), **H_A2 supported** (1/60), **H_A3 supported** (0 false detections; limited resolution, upper bounds 4.4 % and 17.6 %).
- **H_S1:** the largest |ε| with ≥ 90 % recovery is 0: a 0.3 % scale error already destroys recovery. The detector must therefore know the delivered resolution relative to the marked canvas exactly (it does when the platform serves a known ladder size; the rescale to the canonical canvas then removes the mismatch, as in EXP-005/007), and any unknown-scale search would need a step finer than about 0.1–0.2 % over the whole plausible range.

## Notes
- Alignment is selected by max mean|z| on 2 frames and followed by a **single** CRC test; the CRC is not evaluated per candidate, so the 576-fold multiplicity discussed in EXP-009 does not apply to this procedure (its extension to ~3,000 candidates only increases the selection among noise correlations, which the 0/102 controls do not contradict but cannot resolve at the 1e-6 level).
- Cost: the search takes about 20 s per file on one core at 1280×720 (3,136 candidates × 2 frames).

## Limits
Translation only, top/left offsets; no rotation, mirror, perspective, nor translation combined with scaling; the scale-mismatch emulation anchors the grid at the top-left, so a centred zoom is untested; generic x264; one real source video plus one synthetic pattern. A tile-wise (local) alignment to absorb small scale errors is an untested idea, not a result.
