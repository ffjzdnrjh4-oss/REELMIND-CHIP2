# ERRATA — corrupted `cockatoo` excerpts in EXP-029 … EXP-033 (found 2026-12-12, this phase)

## What was wrong
`lab.make_clip` cut excerpts with **input-side seeking** (`ffmpeg -ss START -i SRC`). For the corpus source `cockatoo.mp4` (H.264 High 4:4:4 Predictive, no frequent IDR frames) seeking to a start of **5 s or 10 s** made the decoder run without valid reference frames: ffmpeg printed `error while decoding MB …` (109 messages for the 12-s decode from 5 s; the same decode from the start of the file, or an output-side seek `-i SRC -ss START`, gives **0** errors). The excerpts `cockatoo@5` and `cockatoo@10` were therefore partly concealed/gray — a much smaller, flatter file (730 kB vs 2.1 MB for the clean excerpt) — and are **not** the content of the original video. I did not notice because the lab harness did not capture ffmpeg's stderr. Scan of every excerpt in `/tmp/exp029` (4 sources, 12 clips): only `cockatoo@5` and `cockatoo@10` are affected; `user`, `bbb`, `bikes` and `cockatoo@0.5` decode with 0 errors.

## Affected experiments (rows that used the glitched excerpts)
EXP-029 (cockatoo@5, @10: 24 of 36 marked masters' cockatoo share), EXP-030 and EXP-031 (same masters / same 12 clips), EXP-032 (12 clips), EXP-033 (cockatoo@5, 4 of 24 jobs). The kit builder of `experiments/human_test` had the same call (fixed before any kit was built). EXP-034/036 (audio only) and EXP-035 (cockatoo@2, 0 errors, and cockatoo@0 as "other" content) are not affected.

## Fix
`lab.make_clip` now seeks on the output side and **raises** if the decode reports `error while decoding`. `lab.load_rows` honours `REELMIND_EXCLUDE="source:start,…"`. Clean excerpts were regenerated. Re-analysis excluding the two glitched excerpts is in `experiments/errata/` (tables copied from a scratch re-analysis; the original tables are kept unchanged next to their reports). Clean replacement runs: see EXP-029b / EXP-033b below when present.

## Effect on conclusions (re-analysis without `cockatoo@5, @10`)
- **EXP-029**: pooled α8 n10 mild transforms 30/30 (was 36/36); harsh (crf36, abr 0.5×) α8 19/20, a12_n2 18/20, α6 14/20 (was 21/24, 20/24, 16/24). a6 vs a8 paired McNemar p = 0.0625 (was 0.0156): "α6 is significantly worse than α8" is **no longer significant at 0.05** (5 vs 0 discordant cells, was 7 vs 0). Cockatoo-specific numbers change a lot (α8: PSNR_Y 40.9 dB, size ×2.45 — the clean handheld clip behaves like the other sources, not 47.3 dB/×1.83).
- **EXP-031**: closed-set (N = 1000, per-file calibration) 60/60 vs blind 53/60 (was 71/72 vs 59/72); null 1/1470 (Wilson 0.0001–0.0038). Unchanged in substance.
- **EXP-032**: the Watson-driven design still equalises visibility across sources, but the plain-α spread is **1.9×** (max/min mean D, std α6), not 4.19× — the larger figure was inflated by the glitched flat clip (D 0.43). H_W1 verdict unchanged in direction (see `experiments/errata/EXP-032…`). Mean D at std α8 is 5.70 (not 4.85).
- **EXP-033**: pilot1.5 core exact 44/44 (was 52/53), base 0/44; H_G4 still falsified (Watson D +134%, size +34%); tile still rejected; controls 0/40 accepted.
- No hypothesis verdict flips except the a6-vs-a8 significance noted above.
