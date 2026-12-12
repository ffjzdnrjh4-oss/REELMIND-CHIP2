# EXP-022 — registry identification on stored EXP-008 signatures

Local engineering only (Architecture C identification); H3–H5 NOT TESTED; nothing here concerns the platform's own matching. Pre-registered (`config.json`) before the run; offline, no new video processing (`run.py` reads `experiments/EXP-008-signature/results.json`).

## Result (216 queries: 12 segments × 6 visual transforms × 3 late-start offsets k = 0, 1, 2 samples)
- **H_R1 supported:** closed-set top-1 correct 216/216 (mean best distance 0.010, max 0.0635; smallest margin to the runner-up 0.0635).
- **H_R2 supported:** with the query's own reference removed from the registry, 215/216 queries were correctly rejected (accept threshold 0.13). The single false accept: segment 1007, `crop_5_3`, k = 2, distance 0.127 (just under the threshold); the smallest distance for any unregistered query was 0.127.
- **H_R3:** no closed-set failures; the one open-set error sits within 0.003 of the threshold, so the rejection margin is thin.

## Limits (important)
12 items from one video in a single monochrome style; 6-sample (3-s) signatures; the threshold 0.13 was derived from the same 12 segments (in-sample, so both rates are optimistic); late start was simulated by dropping samples rather than shifting a real clip; no audio in the decision. A realistic registry of hundreds of videos needs a larger calibration set, longer signatures and an indexed nearest-neighbour search (the current matcher is a linear scan). `reelmind_chip/registry.py` is a prototype with tests (`tests/test_registry.py`).
