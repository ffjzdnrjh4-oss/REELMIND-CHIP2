# Exploration (not pre-registered): time-scale tolerance of the audio v2 detector

Probe `probe.py`, raw rows `results.json`; 3 hosts (user_a, speech_a, tonal) at −32 dB, no codec and AAC 64 k, received audio time-scaled by ffmpeg `atempo` (pitch-preserving) or `asetrate+aresample` (plain resampling).

Result (exact content-id recovery, n = 3 per cell): **only the unscaled audio (rate 1.0) decodes (3/3 for none and for aac64); every other tested ratio fails 0/3**, including a plain resampling error of **0.01 %** (asetrate 1.0001 / 0.9999) and `atempo` 0.999 / 1.001 / 0.99 / 1.01 / 0.95 / 1.05 / 1.25.

Why this is expected: the decoder uses one lag for the whole 10.44 s layout (501 120 samples). A tolerable end-to-end drift is about the resolution of a 0.5–4 kHz burst (≈ 0.25 ms = 12 samples), i.e. a time-scale error of ≈ 2·10⁻⁵. A drift-tolerant decoder would need a time-scale scan (hypothesis step ≈ 5·10⁻⁵ for the full layout) or per-block lag tracking; not built (cost ~40 hypotheses × several seconds per file for ±0.1 %, and large speed edits additionally distort the bursts under pitch-preserving WSOLA).

Consequences stated honestly:
- A speed edit or any audio retiming (even 0.01 %) loses the **audio** marker. The **video** marker is static and survives speed changes (EXP-035: speed 1.25× / 0.5×, 48/48 cells), which is the reason to keep two channels.
- Standard re-encodes (AAC / MP3 / Opus, resampling to 44.1/48 kHz with exact duration) do not change the time scale and were decoded (EXP-036); whether a given platform pipeline conforms audio duration to video by stretching is **unknown (H3 territory)**.
- Status: **open limit, documented, not eliminated.** First candidate for further work if audio retiming turns out to occur on the target pipeline.


## Update (EXP-047)
The open limit is now **partly solved** for plain-resampling time-scale errors up to |eps| <= 1.5e-3: `reelmind_chip/audio_rate.py` (joint lag + time-scale search) recovers 209/252 retimed cells vs 0/252 for the fixed-lag detector, with 0 false detections in 84 controls (`experiments/EXP-047-audio-rate-scan/REPORT.md`; opt-in CLI `--audio-rate-scan`). Larger errors, real speed edits and pitch-preserving tempo changes (WSOLA) remain unsolved.
