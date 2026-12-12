# EXP-009 — null false-positive rate of FEC + CRC-16 + version rule

Type: Monte-Carlo of the decision rule only, under a Gaussian null for the 108 per-symbol statistics. **Not video, not platform evidence.** Pre-registered in `config.json` before the run; `run.py` unchanged; 20,000,000 trials, seed 424242, 4 workers, 717 s.

## Result
| quantity | value |
|---|---|
| false detections | 9 / 20,000,000 |
| rate | 4.5e-7 (Poisson 95% interval of the count 4.12–17.09, i.e. rate 2.1e-7–8.5e-7) |
| naive 2^-20 expectation | 19.07 hits (9.5e-7) |
| P(≥1 false detection) for K = 1 / 64 / 576 hypotheses, observed rate | 4.5e-7 / 2.9e-5 / 2.6e-4 |

## Hypotheses
- **H_N1 supported (as pre-registered):** the Poisson interval [4.12, 17.09] overlaps the allowed band [0.33, 3] × 19.07 = [6.3, 57]. The observed count is below the uniform-output expectation (nominal 2^-20 sits just outside the exact 95% interval, 17.1 < 19.07): the Viterbi output is constrained to codewords, so it is not exactly uniform. The direction is favourable but is not a guarantee; no claim beyond "same order as 2^-20, probably somewhat lower".
- **H_N2 reported:** with the observed rate, a search over K alignments multiplies the false-alarm probability approximately by K (K=576 gives about 2.6e-4; using the upper bound 8.5e-7 gives about 4.9e-4). This applies if a CRC were tested per alignment candidate. The implemented search (`pipeline.decode_aligned`) picks the alignment by max mean|z| and then tests the CRC once, so K does not multiply the false-alarm probability that way (see EXP-012; empirical controls 0/102).

## Limits
Gaussian null only; real wrong-key or unmarked video statistics may be non-Gaussian and correlated across blocks. The video-level evidence is the empirical control series (0 detections in 176 unmarked and 1408 wrong-key decodes in EXP-002, and zero in later experiments) — too small to resolve 1e-6 by themselves. A single per-video decode has false-alarm risk of order 1e-6; a catalogue-wide scan of N videos has N×1e-6.
