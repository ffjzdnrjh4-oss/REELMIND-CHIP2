# EXP-007 — rate-controlled (ABR) delivery profiles on a 9:16 canvas

Pre-registered (`config.json`), single run (`run.py`, 24 jobs, 312 s; `results.jsonl`, `summary.json`, `results-table.md`, `analyze.py`). Stage **H0–H2 local only**. Two portrait contents derived from the user's real video (1080x1920), 4 trials each, SS + FEC, 8 decodes per (condition, transform). Profiles are generic x264 one-pass ABR settings, **not** Instagram's.

| alpha | floor | PSNR_Y | SSIM_Y | size× | 720x1280 @1500k | 720x1280 @800k | 540x960 @800k | 360x640 @400k |
|---|---|---|---|---|---|---|---|---|
| 8 | 0.05 | 44.6 | 0.984 | 1.31 | 8/8 | 8/8 | 8/8 | **0/8** (BER 0.45) |
| 8 | 0.35 | 43.0 | 0.968 | 1.42 | 8/8 | 8/8 | 8/8 | **0/8** (BER 0.45) |
| 10 | 0.05 | 42.9 | 0.978 | 1.40 | 8/8 | 8/8 | 8/8 | **0/8** (BER 0.44) |

Delivered sizes per 3 s clip: 478 KB, 252 KB, 253 KB, 118 KB (marked files).

- **H_R1 (as pre-registered: >= 14/16 per transform): not evaluable as written.** The pre-registration assumed 16 decodes per transform, but each (condition, transform) cell has 8 (2 contents x 4 trials), so the literal threshold is unreachable and `analyze.py` prints "supported: false". Amendment, stated openly: pooling the two alpha=8 floor conditions gives 16 decodes per transform and 16/16 on 720w@1500k and 540w@800k, which meets the intended criterion. The error is in the protocol arithmetic, not in the data.
- **H_R2 (descriptive):** the failure boundary lies between 540x960 @ 800k (8/8) and 360x640 @ 400k (0/8, BER ~0.45 = chance). Scale (1/3) and bitrate (400k) are confounded in this run; cause not isolated. alpha=10 does not rescue it.
- **H_R3 (descriptive):** alpha=10 gives no advantage over alpha=8 at these profiles and costs SSIM_Y (0.978 vs 0.984 at floor 0.05).
- Controls: 0 valid detections in 16 unmarked and 96 wrong-key decodes (Wilson upper 19 % / 3.9 %; small n).
- Observed: floor 0.05 beats 0.35 on SSIM_Y (0.984 vs 0.968) and size (1.31x vs 1.42x) with identical recovery on this content.

Limits: ABR settings are illustrative; one real source (inverted variant is the same footage); the 360p profile is an extreme case. Nothing here concerns Instagram's handling (H3).
