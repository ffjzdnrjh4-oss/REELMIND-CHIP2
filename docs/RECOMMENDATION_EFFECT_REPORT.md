# Recommendation-effect report (H3–H5) — status 2026-12-12

**Status: no data. H3, H4 and H5 are NOT TESTED.** Nothing has been published to Instagram, no platform analytics were collected, and no experiment in this repository (EXP-001…EXP-009) touches the platform. Local decoding of the marker (H2, own detector) says nothing about platform ingestion.

## What the primary sources say (read 2026-12-12; see `research/SOURCE_REGISTER.md`)
- META-011: recommendation eligibility requires original content with no *visible* watermarks; originality is decided by audio and visual matching. No creator-defined marker, metadata field or hidden signal is documented as a ranking input.
- META-010: Meta reads C2PA/IPTC "AI generated" information and its own invisible watermarks to *label* images; it states it cannot yet detect such signals for other companies' video/audio, and acknowledges markers can be stripped.
- META-002/003/004/008: ranking is a multi-stage funnel over learned embeddings and engagement predictions; no disclosure maps a creator-embedded bit pattern to a ranking feature.
Consequence: the strongest honest hypothesis supported by documents is H3-weak: *the platform may compute content-based audio/visual signatures* (which our Architecture C also computes locally, EXP-008). A *marker* channel has no documented reader.

## Minimum experiments before any effect claim
1. **H3 pilot (needs the user's authorisation, own account, no engagement manipulation):** upload one pair — identical video, marked vs unmarked — to a private/test account, download the platform's delivered rendition through official tools, and run the detector. This tests only survival through the real pipeline (H1/H2 on the real platform), not ingestion.
2. **H3 proper:** needs an observable platform response that depends on the marker (e.g. a documented label, a matching/duplicate decision). Absent such an observable, H3 cannot be established from outside.
3. **H4:** randomised assignment of N videos to marked/unmarked, pre-registered outcome from official Insights (reach from non-followers, per-post), covariate balance on topic/duration/time, analysis plan fixed before posting. Sample size from `docs/EXPERIMENT_PROTOCOL.md`; per-post reach is heavy-tailed so use log-scale/rank tests and report intervals.
4. **H5:** replication on a new set and time window with the same analysis.

## Confounds that must be controlled
Posting time, topic, follower state, audio track, caption/hashtag, early engagement feedback loops, re-encoding side effects of the marker itself (file-size overhead, minor quality change), interference between posts of one account.

## Forecaster policy (if built later)
A target-views forecaster may only output a calibrated interval from the account's own historical official analytics, must refuse below a minimum n, must show the interval and not a point promise, and must never state that the marker or any technique guarantees views. No such tool exists in the repository yet; it would be a descriptive model, not evidence of a marker effect.
