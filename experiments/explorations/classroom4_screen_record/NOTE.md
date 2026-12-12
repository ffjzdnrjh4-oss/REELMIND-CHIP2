# Exploration (NOT pre-registered): why does `classroom` @ 4 s fail the screen-record chain with every pilot arm in EXP-046?

Files: `probe.py` (candidate list with the payload statistic of each candidate), this note. Raw numbers are quoted below because the probe prints them; the diagnostic scripts used for the last two checks were run from `/tmp` and are reproduced in the commands at the end.

## Observations (K12 amp 1.0, key `exp046-classroom-4`, α 8, 1920×1080 → screen-record chain → 1080×1920 portrait frame, CRF 23)
1. The estimate finds the right linear part: A = diag(0.5208, 0.5204) (both signs appear in the candidate list because the real pilots make the spectrum symmetric).
2. **The signal is there.** Taking B from the estimate and the nominal translation t = (40, 678): all 12 pilots have DTFT amplitudes 52 000–156 000 against a null rms of 11 900, and the **refined coherence at the true translation is 0.947** (per-pilot phase cosine ≥ 0.81).
3. **The true translation was never refined.** The translation window is about ±1090 × ±1269 px; the integer-grid raw score map has **316 553 local maxima**. The true peak, sampled 0.28 / 0.23 px off its grid point, has raw coherence 0.812 and **rank 49** among the raw maxima (the best raw maxima have 0.88–0.89), so with `N_LOCAL_MAXIMA = 24` it is not among the refined candidates. The refined spurious candidates reach coherence 0.938, only 0.01 below the truth.
4. Raising the number of *kept* candidates does not help (`N_CANDIDATES` 6 → 24: none of them is the truth, z ≤ 5.3 on 40 frames); raising the number of *refined* raw maxima does:

| `N_LOCAL_MAXIMA` | sync | exact payload | closed-set accepted | mean abs z | wall time |
|---|---|---|---|---|---|
| 24 (default in EXP-046) | yes | no | no (wrong id) | 11.2 | 37.7 s |
| 48 | yes | no | no | 11.2 | 36.0 s |
| **128** | yes | **yes** | **yes** | **73.4** | 37.0 s |
| 256 | yes | yes | yes | 73.4 | 34.9 s |

## Earlier wrong guesses (kept for the record)
- "The payload does not survive the 0.52× downscale of a 1080p frame" (EXP-042 report): refuted by `../scale_boundary/NOTE.md`.
- "The upper pilots land above Nyquist after the 0.52× downscale and the black pad adds interference" (first reading of the probe output in this exploration): the largest per-axis received pilot frequency for this key is 0.39 cycles/px (< 0.5), and the pilots are strong, so this is not the cause.

## Consequence
The failure is the same estimator-ranking defect as before, at a larger scale: the refinement budget (raw maxima refined per sign) must grow with the translation window. This is tested as a general change in **EXP-049**; one file is not evidence of generality.

## Commands
`python3 probe.py 4 1.0 [N_CANDIDATES]` (needs the EXP-042 clips in `/tmp/exp042`); the N-scan decoded `/tmp/probe_c4/sr_4_1.0.mp4` with `pipeline.decode_geometric(..., method="pilot")` after setting `geometry.N_LOCAL_MAXIMA`.
