# EXP-004 — masking floor ablation (FEC marker)

Pre-registered (`config.json`), single run (`run.py`, 80 jobs, 351 s; `results.jsonl`, `summary.json`, `results-table.md`, `analyze.py`). Stage **H0–H2 local only**. Segments E–H reused from EXP-003 (disclosed; new keys/ids), 4 trials each, n=16 per cell, FEC on, equal-weight detector. Unmarked CRF-18 exports are about 0.95–1.28 MB per 3 s (about 3 Mbps).

| floor | alpha | export PSNR_Y | SSIM_Y | size× | crf33 | scale75+crf28 | crf36 |
|---|---|---|---|---|---|---|---|
| 0.35 | 6 | 42.52 | 0.9734 | 1.33 | 15/16 | 16/16 | 7/16 |
| 0.35 | 8 | 40.51 | 0.9598 | 1.393 | 16/16 | 16/16 | 16/16 |
| 0.0 | 8 | 41.35 | 0.9758 | 1.38 | 16/16 | 16/16 | 16/16 |
| 0.0 | 10 | 39.69 | 0.9671 | 1.439 | 16/16 | 16/16 | 16/16 |
| 0.0 | 12 | 38.30 | 0.9575 | 1.475 | 16/16 | 16/16 | 16/16 |

- **H_M1 NOT SUPPORTED.** Floor 0.0 changes size ratio by only -0.013 (95% bootstrap CI -0.024..-0.002) at alpha=8; the pre-registered threshold was <= -0.05. Marking flat blocks is **not** the source of the size overhead.
- **H_M2 SUPPORTED.** Floor 0.0 matches floor 0.35 at alpha=8 (16/16 vs 16/16 on both target transforms; also 16/16 at CRF36).
- **H_M3 (descriptive).** Non-dominated on (size, exact crf33 & scale75): floor0.35/alpha6 and floor0.0/alpha8. Floor 0.0 at alpha=8 gives higher PSNR_Y (+0.8 dB) and clearly higher SSIM_Y (0.976 vs 0.960) than floor 0.35 at the same alpha with the same recovery — a modest, measured quality gain (proxies only).
- Controls: 0 valid detections in 48 unmarked and 240 wrong-key decodes (Wilson upper 7.4 % / 1.6 %).
- Observed (not tested for cause): the +33..48 % file-size overhead of the marked CRF-18 export persists at every operating point. It is a property of the creator-side export (extra noise must be coded), not of flat blocks. Whether it matters after the platform recompresses is unknown (H3 territory).

**Current best local operating point (candidate, one source video):** SS, FEC rate-1/2 K=7, alpha=8, mask floor 0.0, equal-weight detector: 16/16 exact on crf33, scale75+crf28 and crf36 (Wilson lower bound 0.81 each), export PSNR_Y 41.4 dB, SSIM_Y 0.976, size 1.38x. Not validated on other content (EXP-005).
