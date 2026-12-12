# EXP-025 — audio marker, weakest working strength (rerun after fixing a clipping flaw)

Local H0–H2 on the audio channel only; H3–H5 NOT TESTED; audibility NOT tested (objective SNR only, no listening test). Pre-registered (`config.json`, committed before the run); one run of ~1.5 min. Same source audio and marker as EXP-023; 9 files per cell (3 segments × 3 keys), 14-s segments.

## Why this run exists (disclosed flaw)
EXP-023/024 embedded with `np.clip(..., -1, 1)`. The source audio (AAC decode) peaks at 1.45 and 5.2 % of its samples exceed full scale, so the embedder clipped the **host** independently of the marker: the SNR column of EXP-023/024 saturated near 22 dB regardless of strength, and clipping probably damaged the marker at peaks. `embed()` no longer clips and `snr_db` is a host-to-watermark ratio. EXP-023's qualitative conclusion (ceiling at −12…−20 dB) stands; its SNR column and EXP-024's edge values are superseded by this report.

## Results (exact recovery, 9 files per cell)
| strength | host-to-watermark SNR | none | aac 48k | aac 24k + 22.05 kHz | mp3 128k | resample 16 kHz | trim 0.3 s |
|---|---|---|---|---|---|---|---|
| −20 dB | 21.5 dB | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 | 9/9 |
| −26 dB | 27.5 dB | 8/9 | 8/9 | 8/9 | 8/9 | 8/9 | 8/9 |
| −30 dB | 31.5 dB | 2/9 | 3/9 | 2/9 | 2/9 | 2/9 | 4/9 |
| −34 dB | 35.5 dB | 0/9 | 0/9 | 0/9 | 0/9 | 0/9 | 0/9 |

Controls: 0/36 unmarked, 0/216 wrong-key detections.

## Verdicts
- **H_A1 supported:** at −26 dB every transform recovers 8/9.
- **H_A2:** the lowest strength meeting the criterion is −26 dB (SNR 27.5 dB); the cliff lies between −26 and −30 dB. The identical counts across transforms (8/9 each) show that the lossy codecs and the resampling are not the limiting factor here — the limiting factor is the correlation SNR itself (the marker fails in the clean file at −30 dB too), so a longer symbol time or lower code rate would extend the range at the cost of capacity/length.
- **H_A3:** EXP-024 (flawed) had 7/9 at −26, 5/9 at −30 and 2/9 at −34 dB; the fixed run is slightly better at −26 dB and worse at −30/−34 dB. The SNR labels of EXP-024 were wrong (21–22 dB at every level), as explained above. So the clipping flaw did not systematically help or hurt recovery; it only corrupted the SNR figure.

## Limits
One recording and three 14-s segments (the payload needs ≈ 10.4 s of audio plus an offset); mono; generic ffmpeg codecs; stereo/multi-channel untested; no listening test, no PESQ/ViSQOL, so 27.5 dB SNR is **not** shown to be inaudible; replaced audio tracks (common on Reels) remove the marker. Counts of 8/9 per cell leave a wide interval (Wilson 0.57–0.98).
