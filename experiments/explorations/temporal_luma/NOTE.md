# Exploration (NOT pre-registered): geometry-invariant temporal luma channel — judged not promising

Idea: add a uniform luma offset ±d to whole frames following a key-derived ±1 chip sequence (time-based chips, 12 chips/s, ordered static dither so the mean offset is exact). A global per-frame mean is invariant to flip/rotation/scale/crop, so it would need **no spatial pilots** (EXP-033/037 cost +55…+140 % Watson-D proxy) for geometry. Exploratory scripts: `noise.py` (host noise), `go_nogo.py` (chip error rate after transforms). Local, 3 sources, one run; **not evidence for or against anything beyond this list**.

Measured
- The embedding itself survives the codec: marked−original per-frame mean difference correlates 0.9996 with the intended ±1 sequence after the crf-18 export (user clip, d = 1.0).
- Host noise in the per-chip (12/s) global luma after a 0.8 s median detrend: user 0.19–0.38, bbb 0.23–0.85, bikes 1.4–2.3, cockatoo 0.85–4.6 gray levels (grid-median variant is not uniformly better). On the user clip used for the go/no-go the raw per-chip series spans 27–39 levels with a 9-level jump (fade/cut), i.e. strong non-stationary host drift.
- A crude detector (chip mean minus the mean of ±w neighbouring chips) gives chip error rates 0.17 (w = 2), 0.24 (w = 4), 0.40 (w = 12) at d = 1.0 on that clip: drift removal, not the codec, is the bottleneck (unmarked control: 0.52 ≈ chance; oracle with the unmarked reference: 0). Earlier probe with a 9-frame moving-average high-pass distorted the marker itself and is discarded.
- Because the host drift is not stationary, a usable detector needs Manchester/differential coding (2 chips per symbol → a 108-symbol codeword + preamble ≈ 21 s at 12 chips/s) or a joint drift fit.

Why not pursued further
1. **Visibility.** ±1 gray level on the whole frame is ≈ 0.8 % Weber contrast at mid-gray; flicker sensitivity for large uniform fields at 5–10 Hz is highest exactly where this signal's energy sits (literature: de Lange curve; NOT measured here). Lowering d below ≈ 1 is not an option because per-chip host noise is 0.2–2 levels on our hosts. No human data; the human kit could add a flicker level if the user wants it tested.
2. Duration ≥ 20 s, sensitivity to cuts/speed changes/fades and to compositing (PiP: the marked area fraction scales d), no spatial masking possible for a global modulation.
3. The spatial pilot arm (EXP-033/037) is measurable with the Watson proxy; this channel is not (global flicker is outside a spatial JND model).

Status: documented as a rejected alternative on engineering grounds, with the above caveat that the visibility argument rests on the literature, not on an experiment.
