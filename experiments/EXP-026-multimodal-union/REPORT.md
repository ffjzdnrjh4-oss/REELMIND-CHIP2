# EXP-026 — multimodal marker: same registry id in video and audio

Local H0–H2 with our own detectors; H3–H5 NOT TESTED; neither visibility nor audibility tested. Pre-registered (`config.json`, committed before the run); one run (409 s). Portrait 1080×1920 clips of 14 s from the user's video (2 contents × 3 trials = 6 files per scenario), video marker alpha 6 / floor 0.05 / n_pos 10 / FEC, audio marker −26 dB (EXP-025 working point) with the same key and the same 28-bit id; delivery by generic ffmpeg ABR/CRF video profiles plus AAC 64k, or with the audio replaced by an unrelated pink-noise track.

## Results (exact id recovery, 6 files per scenario)
| scenario | video | audio | union (either channel) |
|---|---|---|---|
| S1: 540×960 @ 400k + AAC 64k | 6/6 | 5/6 | 6/6 |
| S2: 360×640 @ 400k + AAC 64k | 3/6 | 5/6 | 5/6 |
| S3: x264 CRF 38 + AAC 64k | 3/6 | 5/6 | 5/6 |
| S4: 540×960 @ 400k, audio replaced | 6/6 | 0/6 | 6/6 |
| S5: 360×640 @ 400k, audio replaced | 3/6 | 0/6 | 3/6 |

No file had both channels detecting with different ids (0 disagreements); 0 audio false ids. Controls: 0/30 wrong-key detections on either channel; 0/4 unmarked decodes on either channel (small).

## Verdicts
- **H_M1 supported:** where the video channel is starved (S2: video 3/6) the audio channel recovers 5/6 and the union 5/6.
- **H_M2 supported:** with the audio replaced (S4) the video marker still recovers 6/6 and the audio marker detects nothing (0/6).
- **H_M3 (descriptive):** the union is never worse than the better channel. In S1 it exceeds the audio channel alone (6/6 vs 5/6); in S2/S3 it equals the audio channel (5/6) while the video channel has 3/6; in S4 it equals the video channel (6/6). The channels fail in a mostly complementary way (video under starved bitrate/harsh CRF, audio under replacement); S5 is the case where both fail.

## Limits
6 files per scenario; one source video; the audio channel failed on 1/6 files in every kept-audio scenario (not diagnosed); same key for both channels is a design choice; generic ffmpeg; no listening/visibility test; pink noise stands in for a library track. The audio marker needs ≥ 10.4 s of audio, so very short Reels carry the video channel only. This says nothing about any platform reading either channel.
