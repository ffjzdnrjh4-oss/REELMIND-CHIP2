# Platform pilot protocol P1 — does the marker survive the real delivery pipeline? (NOT YET RUN)

**Status: planned, requires the account owner's explicit go-ahead; nothing has been uploaded or sent anywhere.** This pilot tests only survival (H1/H2 on the real pipeline). A positive result is **not** H3 (platform ingestion) and says nothing about ranking.

## Preconditions
- The account owner uploads their own test clips through the normal app/web upload to an account they control, at the most restricted audience the app offers, with no promotion, no engagement from other accounts, no bots. Use neutral test material (a clip without third-party rights issues and without private persons' data) rather than personal footage when possible.
- Keys live outside the repository (`--key-file`). Content ids are registry keys; keep the registry (id → clip, parameters, preflight result) outside the repository or without private identifiers.
- Do not use features whose terms forbid it; follow the platform's current terms and read the in-app download/save options as they exist at execution time. Record exactly what file each retrieval route yields (it may be re-rendered or carry overlays; a **screen recording is a different pipeline** and must be labelled separately).

## Material (prepared offline, reproducible with the CLI)
6 clips of 10-15 s at 1080×1920 (multiple of 8, H.264 + AAC, CRF 18, 30 fps), exported once:
- 3 marked clips (`python -m reelmind_chip preflight` first; accept only if `all_exact`; use `tune.autotune` for the setting, margin 0 or 1 decided before the run) and 3 unmarked twins made from the same source with identical export settings.
- One extra positive control: a marked clip at the strongest setting in the ladder (alpha 12 / floor 0.35), to learn whether failure is strength-related.

## Procedure
1. Compute and store SHA-256 of every file and the preflight JSON.
2. Upload in randomised order (seed fixed in advance), one clip at a time, same caption policy (none or identical), no audio change.
3. Retrieve the delivered rendition through each route the platform officially offers to the owner (record route, date, app version).
4. For each retrieved file: `ffprobe` (resolution, bitrate, fps, codec), then `decode_aligned` and plain decode with the registered key and with a wrong key; the unmarked twins go through the same decoders.
5. Fill a results table: clip, route, delivered size/bitrate, detected, exact, BER, mean|z|, alignment found.

## Pre-registered reading of the result (no re-tuning inside the pilot)
- **Survives:** ≥ 5/6 marked clips exact, 0 detections in unmarked twins and in wrong-key decodes → report "survives the observed delivery route(s) for these clips"; only then consider a larger H1 round.
- **Fails:** otherwise. Diagnose with the delivered file's resolution/bitrate against EXP-007/EXP-010 (bitrate-driven loss at ~400 kbit/s class), geometry against EXP-012, before any new strength. Any new strength is a new pre-registered round.
- Either way H3, H4, H5 remain NOT TESTED. n = 6 gives wide intervals (Wilson for 5/6: 0.44–0.97); this is a feasibility pilot, not an estimate.

## Risks to log
Account-level policy risk of uploading altered media is the owner's to judge; the marker is invisible by design but imperceptibility is unverified (no human test), and the platform's rules on "visible watermarks" (META-011) are about visible marks only. No claim is made that the marker helps or hurts distribution.
