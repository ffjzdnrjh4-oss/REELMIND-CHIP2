# EXP-008 — content signature (Architecture C prototype)

Pre-registered (`config.json`), single run (`run.py`, results in `results.json`, `summary.json`, `analyze.py`). Local engineering only; **no statement about Instagram** (H3–H5 NOT TESTED). Contents: 12 non-overlapping 3-s segments of the one user video (consistent monochrome style, so discrimination is a hard test but the catalogue is not diverse). Time-aligned comparison, no offset search.

Visual (63-bit DCT hash every 0.5 s; distance = mean Hamming over aligned samples):

| transform | same-content mean (max) | different-content mean (min) | AUC | id28 unchanged |
|---|---|---|---|---|
| x264 CRF33 | 0.005 (0.016) | 0.404 (0.222) | 1.0 | 42 % |
| scale 0.75 + CRF28 | 0.006 (0.011) | 0.403 (0.217) | 1.0 | 25 % |
| fps 24 | 0.001 (0.005) | 0.404 (0.222) | 1.0 | 75 % |
| crop 16 px (+rescale) | 0.040 (0.064) | 0.405 (0.206) | 1.0 | 0 % |
| scale 0.5 + CRF23 | 0.002 (0.005) | 0.404 (0.222) | 1.0 | 67 % |
| combo scale+fps+CRF28 | 0.004 (0.011) | 0.403 (0.217) | 1.0 | 50 % |

Audio (33-band spectral-difference bits): AAC 48k same 0.110 (max 0.138) vs different 0.498 (min 0.472); AAC 24k @22 kHz 0.161 (0.214) vs 0.499 (0.478); volume x0.5 0.043 (0.064) vs 0.498 (0.468); volume x2 with clipping 0.077 (0.098) vs 0.498 (0.470). AUC 1.0 each.

- **H_S1 supported** (min AUC 1.0, 12 same / 132 different pairs per transform; coarse). Margin: worst same distance 0.064 vs best different distance 0.206.
- **H_S2 supported** (min AUC 1.0); margin 0.214 vs 0.468.
- **H_S3 supported**: marked (SS alpha 8, FEC, floor 0.05) vs unmarked visual signature distance 0.0009, smaller than any transform's same-content mean.
- **H_S4 (descriptive, confirms expectation)**: a content id obtained by hashing the signature stays unchanged in only 0–75 % of re-encoded clips. Consequence for the architecture: the 28-bit marker id must be a **registry key assigned at registration**; the registry maps it to the signature, and matching of a recovered file to its record must use nearest-neighbour distance on signatures, never exact id equality.

Limits: one video, same style; 12 contents; no temporal-offset search; fingerprints are our own and say nothing about what Instagram's matching sees (META-011 only states that matching on audio and visual signals exists).
