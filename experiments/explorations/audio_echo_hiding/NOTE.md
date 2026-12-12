# Exploration (not pre-registered): echo hiding vs the adopted DSSS audio marker

`probe.py` (raw rows `results.json`). Same 48-bit payload + rate-1/2 K=7 FEC + 108 coded symbols of 0.09 s as the DSSS marker; one coded bit per segment = echo at delay 40 (bit 0) or 64 samples (bit 1) at 48 kHz (0.83 / 1.33 ms), cross-faded; amplitude a relative to the host (level = 20 log10 a dB re host RMS). Detector: real cepstrum per segment, soft value (c[64] - c[40]) / (sqrt 2 * sd of neighbouring quefrencies). **Oracle synchronisation** (layout start known), so the numbers are optimistic for echo hiding. 7 hosts of EXP-044/047, codecs none / AAC 64 / MP3 64 / Opus 24. Exact payload recovery (CRC + version) out of 7 hosts, mean raw BER in brackets:

| echo amplitude | level | none | aac64 | mp3_64 | opus24 |
|---|---|---|---|---|---|
| 0.30 | -10.5 dB | 7/7 (0.01) | 6/7 (0.09) | 4/7 (0.12) | 3/7 (0.29) |
| 0.20 | -14.0 dB | 7/7 (0.01) | 5/7 (0.14) | 2/7 (0.22) | 3/7 (0.36) |
| 0.14 | -17.1 dB | 7/7 (0.03) | 2/7 (0.22) | 1/7 (0.28) | 1/7 (0.39) |
| 0.10 | -20.0 dB | 6/7 (0.06) | 2/7 (0.26) | 0/7 (0.33) | 0/7 (0.44) |
| 0.07 | -23.1 dB | 4/7 (0.14) | 1/7 (0.32) | 0/7 (0.38) | 0/7 (0.47) |
| 0.05 | -26.0 dB | 1/7 (0.26) | 0/7 (0.37) | 0/7 (0.40) | 0/7 (0.50) |

Reading: with perfect timing, echo hiding needs about -10 to -14 dB (and still fails on Opus 24 at half the hosts) where the adopted DSSS v2 marker recovers at -38 to -50 dB through the same codecs (EXP-034/036/040/044). That is a gap of roughly 30 dB in watermark level, far beyond what a better echo detector (whitened autocorrelation instead of a plain cepstrum) could close. Echo hiding also has no synchronisation mechanism here (DSSS has the 116-symbol non-coherent layout sync). Whether an echo of that size is audible was NOT assessed (no listening test; echoes at -10 dB are expected to be audible on speech).

Decision: **rejected** as the audio channel; recorded in `docs/COMPETING_ARCHITECTURES.md` (A7). Limits: one simple detector, one delay pair, 7 hosts, no pre-registration. It does not exclude other classes (phase coding, patchwork, frequency hopping), which were not measured.
