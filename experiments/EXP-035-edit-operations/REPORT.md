# EXP-035 — realistic Reels-style edit operations on the video marker

Evidence scope: local lab, H0–H2 with our own detectors; edits are **generic ffmpeg filters, not Instagram's editor**. **H3–H5 NOT TESTED.** Visibility not assessed (α = 8 is the strong setting, see EXP-029/032 for its proxy cost).
Data: `results.jsonl` (128 decodes, 20 controls, no errors), `results-table.md`, `summary.json`. Reproduce: `python3 run.py; python3 analyze.py`. Config and hypotheses committed before the first run.

## Design
4 sources (user, cockatoo, bbb, bikes) × 5 s × 16 edits × 2 arms (base = no pilots; pilot1.5 = geometry pilots of EXP-033), marker α = 8, n_pos = 10, FEC, export crf 18, decoded with rescale-to-canvas (base) or blind pilot sync (pilot1.5); closed-set N = 1000 with per-file calibrated null.
Edits: caption bar + text + sticker, colour grade + vignette, blur, sharpen, denoise (hqdn3d), grain, speed ×1.25 (frame dropping), slow ×0.5 (frame duplication), mid cut, 3 s unmarked intro + outro (marked share 45 %), 2 s unmarked mid insert, double transcode (crf 28 → scale 0.9 + crf 32),
crop-zoom 1.05, Ken-Burns zoom 1.0→1.2, blurred-background 9:16 layout, picture-in-picture at 0.63 scale.

## Results (closed-set accepted and correct id; Wilson 95 % CIs in `results-table.md`)
- **Non-geometric edits (12 edits × 4 sources = 48 cells): base 48/48, pilot1.5 48/48; blind exact 48/48 for both.** Includes caption overlays, grading, blur/sharpen/denoise/grain, speed change in both directions, cuts, a 55 %-unmarked timeline and a double transcode. No failure to list.
- **Geometric edits (crop-zoom 1.05, bg-blur 9:16, PiP 0.63):** base 0/12 (the plain detector cannot see them); pilot1.5 **10/12 (83 %)** — crop-zoom 4/4, bg-blur 4/4, PiP 2/4 (cockatoo and bbb failed; both have sync = True but the payload is not recovered, i.e. the marker area is small after scaling to 0.63 and the pilot sync alone is not enough).
- **Ken-Burns (time-varying zoom 1.0→1.2): base closed 4/4 (blind exact 2/4), pilot1.5 closed 1/4.** Pre-registration expected both to fail; this is a *test-design caveat, not a robustness result*: the zoom starts at scale 1.0, so the first frames are still on the canonical grid and contribute coherently to the static marker sum, while the pilot estimate (taken on the temporal-mean frame) is blurred by the zoom and mis-estimates. A zoom that starts away from 1.0 was not tested and is expected to fail.
- Controls: **0 / 20** unmarked-through decodes accepted (Wilson 95 % upper bound 16 %: small set), **0 / 16** null-decoy acceptances.

## Hypotheses
| id | verdict |
|---|---|
| H_E1 base ≥ 75 % closed-set on non-geometric edits | **supported** 48/48 |
| H_E2 pilot1.5 loses ≤ 10 pp vs base | **supported** (0 pp) |
| H_E3 pilot1.5 ≥ 50 % and base ≤ 20 % on crop-zoom / bg-blur / PiP | **supported** (83 % vs 0 %) |
| H_E4 Ken-Burns fails for both arms (≤ 25 %) | **NOT supported** (base 4/4, pilot 1/4; see caveat — starts at zoom 1.0) |
| H_E5 controls: 0 acceptances | **supported** |
| H_E6 intro/outro and mid-insert blind exact ≥ 60 % (base) | **supported** (8/8) |

## What this does and does not show
- At the strong setting (α 8, not the visibility-optimised setting) the SS block-DCT marker is not disturbed by typical *appearance* edits, retiming, cuts or a second transcode. This is a lab robustness result for generic ffmpeg edits.
- It confirms that the plain marker needs the pilot arm for **any** edit that moves the 8×8 block grid (scale/crop/layout), and that the pilot arm's cost (EXP-033: +73…+140 % Watson-D proxy, +24…+39 % size; see EXP-037 for cheaper settings) is the price of that.
- PiP at 0.63 is a measured limit (2/4); time-varying geometry is an open limit (the Ken-Burns result is not evidence of robustness).
- Only 4 sources × 5 s, a single α, a single run; the "editor" is ffmpeg. Nothing here concerns whether a platform reads the marker.
