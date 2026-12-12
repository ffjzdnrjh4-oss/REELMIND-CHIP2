# EXP-011 — per-video preflight autotune vs fixed alpha 8 / floor 0.05

Local H0–H2 only; H3–H5 NOT TESTED. Pre-registered (`config.json`, committed before the run), one run of 739 s, 24 units (6 contents × 4 trials). Setting chosen on excerpt 0–3 s of a 6-s clip (preflight profiles crf33, scale0.75+crf28, crf36); judged on the disjoint excerpt 3–6 s through four *different* transforms (x265 crf28, double x264 crf28, 24 fps + crf28, 0.5× scale + crf23).

## Outcome
Preflight returned a setting for 19/24 units and "unsafe" (no rung of the ladder passes) for 5: all 4 gradients units and 1 of 4 cellauto units. Mean rungs tried: 3.0.

| content | arm | held-out exact | SSIM_Y | size× |
|---|---|---|---|---|
| real_dark | fixed / minimal / margin | 16/16 · 16/16 · 16/16 | 0.975 · 0.980 · 0.971 | 1.19 · 1.15 · 1.18 |
| real_inverted | same | 16/16 · 16/16 · 16/16 | 0.975 · 0.975 · 0.960 | 1.19 · 1.19 · 1.17 |
| mandelbrot | same | 16/16 · 16/16 · 16/16 | 0.973 · 0.982 · 0.973 | 1.27 · 1.18 · 1.27 |
| testsrc2 | same | 16/16 · 16/16 · 16/16 | 0.985 · 0.980 · 0.937 | 1.14 · 1.17 · 1.27 |
| cellauto | fixed / minimal(=margin) | 4/16 · 11/12 (3 units) | 0.999 | 5.4 · 8.4 |
| gradients | fixed | 0/16 (all 4 units "unsafe") | 0.999 | 0.96 |

Pooled over the 19 markable units (76 unit-transform pairs): fixed 67/76 (0.882, Wilson 0.79–0.94); minimal 75/76 (0.987, 0.93–1.00); margin 75/76 (0.987).

## Verdicts
- **H_T1 supported**: margin ≥ fixed (+10.5 points; 8 pairs only margin recovered, 0 only fixed; exact McNemar p = 0.0078). **Caveat:** the entire gain comes from cellauto, where fixed α8 fails and autotune escalates to α12/floor 0.35 at 8.4× file size; on the four other contents recovery was already 16/16 for all arms.
- **H_T2 not supported**: the minimal setting already recovers 98.7 % on held-out data (the EXP-002 non-generalisation did not reappear here). The margin rung bought nothing measurable and cost SSIM_Y (e.g. testsrc2 0.980→0.937). Default recommendation for this ladder: use `margin=0`; keep `margin=1` as an option for finer protection until tested on more videos.
- **H_T3 supported**: on the 5 "unsafe" units the fixed arm recovered 1/20; refusing was correct for 4 of 5 content-units whose labels came from the preflight, and the one cellauto unit that fixed α8 partly recovered is the only counter-case.
- Preflight savings: for real_dark and mandelbrot the first passing rung was α=6 (the minimal arm improved SSIM_Y by about 0.005–0.009 at equal recovery); the savings are small.
- Controls: 0/48 unmarked and 0/248 wrong-key false detections.

## Limits
Held-out transforms are milder than crf36 (EXP-005 showed testsrc2 fails at crf36; the preflight profile includes crf36, which is why it escalated testsrc2 to α10); n = 24 units with four synthetic contents; excerpts of one clip are correlated; one real source video; generic ffmpeg; local only. "Unsafe" means "this method at these strengths did not survive generic re-encodes", not a statement about any platform. Procedure now in `reelmind_chip/tune.py` (tests in `tests/test_tune.py`), exposed via the Python API; CLI wiring is not done.
