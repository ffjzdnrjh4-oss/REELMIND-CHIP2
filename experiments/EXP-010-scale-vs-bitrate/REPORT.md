# EXP-010 — scale vs bitrate at the 360x640 @ 400k boundary

Local H0–H2 only (generic x264, one source video, 2 contents × 4 trials = 8 per cell). Pre-registered in `config.json`; one run, no re-tuning (227 s). H3–H5 NOT TESTED.

## Result (exact payload recovery, mean BER)
| alpha / floor | PSNR_Y | SSIM_Y | size× | 360w CRF15 | 360w @1500k | 720w @400k | 540w @400k | 360w @400k |
|---|---|---|---|---|---|---|---|---|
| 8 / 0.05 | 44.6 | 0.984 | 1.30 | 8/8 (0.0) | 8/8 (0.0) | 1/8 (0.336) | 0/8 (0.456) | 0/8 (0.456) |
| 12 / 0.05 | 41.5 | 0.971 | 1.49 | 8/8 (0.0) | 8/8 (0.0) | 8/8 (0.0) | 3/8 (0.208) | 0/8 (0.320) |

Controls: 0/20 unmarked, 0/80 wrong-key detections.

## Verdicts
- **H_S1 (scale-dominated) NOT supported**; **H_B1 (bitrate-dominated) supported.** Downscaling to 360 px wide with enough bits (CRF 15, or ABR 1500k) leaves the payload intact; the same marker is lost at 720×1280 when the encoder gets only 400 kbit/s.
- The mechanistic argument in the pre-registration (frequency index 4 aliases after a 3× downscale) **predicted failure at 360 px and was wrong**; I do not know why the marker survives (not investigated; possibly the strong low-index positions dominate the FEC decision, and the detector rescales before correlating). That prediction should not be reused.
- Delivered size per 3 s: 400k-class files are about 118–120 kB versus 469 kB (360w@1500k) and 601 kB (360w CRF15).
- Alpha 12 rescues 720w@400k (1/8 → 8/8) but not 540w/360w at 400k, at a cost of −3.1 dB PSNR_Y, −0.013 SSIM_Y and +19 points of file size relative to α8.

## What this means (and does not)
Survival is governed by the bits the delivery encoder spends per pixel — not by the downscale itself — in this model. At ~400 kbit/s the encoder wipes out an α=8–12 mid-frequency luma mark; the boundary lies between 800k and 400k for 720×1280 (EXP-007: 8/8 at 800k). Whether any real delivery rendition is that starved is unknown, since the real ladder is not known to this project. Nothing here says anything about platform ingestion. Limits: n=8 per cell; ABR settings are generic x264; sources are 3-s excerpts of one video; an interaction between bitrate and content complexity was not tested.
