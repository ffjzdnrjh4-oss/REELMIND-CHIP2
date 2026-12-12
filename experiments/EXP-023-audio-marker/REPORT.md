# EXP-023 — audio-channel spread-spectrum marker (Architecture A2)

Local H0–H2 on the audio channel only; H3–H5 NOT TESTED. Audibility NOT tested (objective SNR only; no listening test). Pre-registered (`config.json`, committed before the run); one run of ~1.5 min. Source: the user's own audio (AAC 48 kHz stereo → mono), three 14-s segments, 3 keys each = 9 files per cell. Marker: 48-bit payload + FEC rate 1/2 (108 symbols) + 8 preamble symbols, band-limited PN bursts 500–4000 Hz, 0.09 s per symbol, amplitude following the host's local RMS; blind detector with preamble synchronisation (±2 s).

## Results (exact payload recovery, 9 files per cell)
| strength | SNR (dB) | none | aac 128k | aac 48k | aac 24k+22.05 kHz | mp3 128k | vol ×0.5 | vol ×2 + limiter | resample 16 kHz | trim 0.3 s |
|---|---|---|---|---|---|---|---|---|---|---|
| −12 dB | 13.2 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 |
| −16 dB | 16.3 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 |
| −20 dB | 18.7 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 |

Controls: 0/54 unmarked, 0/243 wrong-key detections.

## Verdicts
H_A1 supported (9/9, 9/9). H_A2 supported (9/9 for all four). H_A3: the weakest strength tested (−20 dB, SNR ≈ 18.7 dB) is still at ceiling, so the lower edge of the working range was not reached; see EXP-024.

## Limits
One recording, three segments, 14-s clips (the payload needs ≈ 10.4 s of audio); mono; generic codecs; **SNR 13–19 dB is probably audible** as faint band-limited noise on quiet passages (the amplitude rule follows local loudness but this is untested by listening); a **replaced audio track removes the marker entirely** (common on Reels with library audio). No claim about any platform.

> **Correction (see EXP-025):** the SNR column above was biased by host clipping in the embedder; host-to-watermark SNR at -20 dB strength was measured as 21.5 dB in EXP-025 and rises 1:1 with strength there, so -12/-16 dB correspond to roughly 13.5/17.5 dB (extrapolated, not measured). Recovery counts are unaffected in kind (ceiling).
