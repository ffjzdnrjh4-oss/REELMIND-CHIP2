# Exploration (NOT pre-registered): why did the pilot arm fail on 1080p `classroom` clips (EXP-042 screen-record 0/2)?

Probe `probe.py`, raw rows `results.json` (22 rows); two 1080p clips (`classroom_4`, `classroom_20`), α8 + 12 pilots at 1.5, CRF-18 export, then plain scales, the screen-record chain and two keystone warps, CRF 23; decoded with the pilot geometry (60 sync frames, closed-set N = 1000) and, for plain scales, also with the plain rescale-to-canvas decoder. Local, descriptive, one run. **Estimator = the code as of EXP-042/043 (`geometry.N_LOCAL_MAXIMA` equivalent 3).**

| transform | pilot closed-set hit (2 clips) | notes |
|---|---|---|
| scale 0.75 / 0.6 / 0.52 / 0.5 | 2/2 each | estimated A equals the scale to 4 digits |
| **scale 0.9** | **0/2** | sync "found" but A = **−0.9** (a 180° hypothesis), mean |z| 8–9 vs 55–70 for the right geometry |
| scale 0.4 | 0/2, no sync | pilots above Nyquist after the downscale; **plain rescale-to-canvas decode succeeds (2/2)** |
| screen-record chain (and without overlay / with fps only) | classroom_4 3/3, **classroom_20 0/3** | classroom_20: A = **−0.5208** (wrong sign again) |
| keystone 1 % / 3 % (projective, not affine) | 4/4 | the affine fit with pilots absorbs a mild keystone on these clips |
| plain rescale-to-canvas (scales 0.9 … 0.4, no pad) | 12/12 | the payload itself survives every tested pure scale, including 0.4× |

## Diagnosis
My first hypothesis (EXP-042 report: "the payload does not survive the 0.52× downscale of a 1080p frame") is **refuted**: the plain decoder recovers every pure scale down to 0.4×, and classroom_4 passes the same screen-record chain.
The failures are **wrong-sign geometry hypotheses**. On `classroom_4`/`scale0.9` the estimator's candidate list (6 entries, both signs of B) contained no candidate with t ≈ 0; the true translation had **refined coherence 1.000** (phase residuals at the true t ≤ 5° for all 12 pilots) but was never refined because the translation score is scanned on an integer grid and only the 3 best raw maxima were hill-climbed: the true peak lay ~0.4 px off the grid (raw score 8.11·10⁶) while a spurious lattice point had 8.35·10⁶. Refining 24 maxima and ranking by refined coherence finds it (coherence 1.000 vs the best spurious 0.932). The fix is in `geometry.py` (`N_LOCAL_MAXIMA = 24`); its generalisation is tested in **EXP-046**.
The EXP-042 pilot arm also used 30 sync frames; this probe used 60 and passed classroom_4's screen-record chain — a second, unseparated difference.

## Consequences
- The pilot arm's failures on large frames are an estimator ranking defect (fixable, tested in EXP-046), not a payload limit.
- For pure scale changes a plain rescale-to-canvas decode is an inexpensive fallback when the pilot sync fails (scale 0.4: 2/2 by plain decode, 0/2 by pilots); not wired into the CLI by this exploration.
- Mild keystone warps (1–3 % of the width) are tolerated on these two clips; stronger projective distortions were not tested.
