# Human imperceptibility test kit (video 2AFC and audio ABX)

**Status: kit only. No human has taken this test yet, so there is NO human imperceptibility result in this repository.** The objective proxies (Watson D, SSIM, NMR) rank settings; only this test can say what people can see or hear.

## Protocol (pre-registered here before any data)
- **Video 2AFC (same-device, forced choice).** Each trial shows two clips side by side, synchronised and looping, one unmarked master and one marked master (same content, same export). Left/right is randomised per trial. Question: *"One of these two clips has had a faint hidden pattern added. Which one?"* (left / right; a flag "I am guessing" is recorded). A fixed share of **catch trials** shows two unmarked masters (the answer cannot be right or wrong; the proportion choosing "left" estimates response bias).
- **Audio ABX.** Per trial A = original, B = marked, X = one of the two (random). Question: *"Is X the same as A or the same as B?"* Headphones required. 16 trials per level for a participant who completes the audio part.
- **Levels** are listed in `make_kit.py` (`LEVELS`, `AUDIO_LEVELS_DB`): video alpha 3 / 4.5 / 6 / 8 (alpha 4.5 = closed-set operating point of EXP-032, alpha 8 = blind default), alpha 8 + pilot constellation K12 at amplitude 0.6 (candidate, EXP-037/043) and 1.0, and a pilots-only arm (no payload) that isolates how visible the pilots themselves are; audio −50 / −44 / −38 / −32 / −26 dB (autotune, EXP-040, lands near −46 dB). Each participant sees each level on at least 2 different contents.
- **Contents:** `CONTENTS` uses the lab corpus (the owner's own video `user` plus cockatoo, bbb, bikes — see `experiments/corpus/MANIFEST.json`). The owner's video is private: for participants other than the owner, drop `user` from `CONTENTS` (or pass `--contents cockatoo,bbb,bikes`) so it is not shared.
- **Smoke test of the generator:** `python3 make_kit.py --out /tmp/kit_smoke --video-only --contents bbb` (builds 7 marked clips + the unmarked master + one catch trial for one content).
- **Participants:** at least 15 (BT.500 practice as reported in `research/LITERATURE_SCAN_2026-12.md`, from a search snippet only), with normal or corrected vision/hearing, own phone or laptop, full-screen, normal viewing distance; device and distance are self-reported in the result file.
- **Outcome per level:** proportion correct pooled over participants, exact binomial test against 0.5 (one-sided), Wilson 95 % CI. A level is called **not detected** only if the one-sided p > 0.05 AND the upper 95 % bound of the proportion is <= 0.60 AND the catch-trial bias is within 0.40-0.60. Otherwise it is **detected** (p <= 0.05) or **inconclusive**. ABX: 12/16 or 15/20 correct per participant is the usual 5 % criterion; pooled analysis is done as for video.
- **What a "not detected" result would mean:** people could not tell marked from unmarked in THIS setup (these contents, clip lengths, devices). It does not mean the marker is invisible everywhere, nor that a platform cannot detect it.

## Files
- `make_kit.py` - builds the kit directory (clips, `trials.json`, `index.html`, `audio.html`) from the lab corpus and a set of levels; the randomisation key is written to `key.json` (keep it away from participants).
- `analyze_human.py` - reads `key.json` and participants' result files and prints the table above.
- `selfcheck.py` - software self-test of the analysis with synthetic responses; it validates the code only and is NOT a result.
- Media are never committed (the user's video is the participant-facing content).
