# EXP-041b — second blinded clean-room round (new implementer, spec revision 2, no role hints)

**Evidence scope:** local lab. Strengthens H2 ("an independent decoder recovers the payload") beyond EXP-041. **H3–H5 NOT TESTED**; says nothing about any platform. Pre-registered in `config.json` (committed before the test set was built and before the implementer was started). Scoring: `score.py` → `results.json`, `results-table.md`; implementer code and report: `independent/`; sealed truth: `truth.json` (synthetic test keys/ids only). Media are not in the repo.

## What changed relative to EXP-041
A different implementer (fresh agent, no shared context) saw only `docs/CLEAN_ROOM_SPEC.md` revision 2 and the 50 test files. The manifest gave every file a key of identical form, so the **wrong-key controls are not identifiable** (EXP-041 leaked two through the key names). 20 controls (video: 6 unmarked + 4 wrong-key; audio: 6 unmarked + 4 wrong-key; the pre-registration said "half/half" — the builder used 6/4). 16 marked videos from 11 sources (the 7 new CC-BY sources, 12-fps, 1080p full-range, 60 fps; 4 files at α 6; ABR 400 k / crf36 / fps24 / scale75), 14 marked audio files (offsets 0–2 s, two-copy layouts, two files with the first 2.5 s of copy 1 cut off, one −44 dB stress file, codecs AAC 64/128, MP3 64, Opus 24, WAV).

## Results
| | independent (round 2) | reference |
|---|---|---|
| video marked (16) | **16/16** | 16/16 |
| audio marked, non-stress (13) | **13/13** | v2: 11/13 |
| audio −44 dB stress file (1) | decoded | decoded |
| controls (20) | **0 false detections** (Wilson upper 16 %) | 0 |
| wrong-id detections on marked files | 0 | 0 |

By audio category (independent / reference of n): plain 3/3 of 3, start offset 6/6 of 6, two copies 2/2 of 2, **first part trimmed 2/0 of 2**, stress 1/1 of 1.

- **H_D1 (video ≥ 80 % of the reference's recoveries and ≥ 12/16): supported** (16/16).
- **H_D2 (audio ≥ 70 % of the reference v2's recoveries on the 13 non-stress files): supported** (13/13 vs 11).
- **H_D3 (0 false detections in the 20 controls): supported** (0/20; an upper bound of ~16 % — not a false-accept *rate*). The implementer also ran decoy keys: 52 video and 294 audio decoy decodes, 0 valid.
- **H_D4 (spec completeness):** every numeric spec vector matched again (payload/CRC, 108 coded bits, 16×16 and 128×64 layouts, burst vectors, DCT cross-checks). No numeric error; 18 numbered ambiguities/omissions, the substantive ones now fixed in the spec (revision 2.1, §6): canvas order W×H, the "±2 s" start range vs files that have lost the layout start, the number of repeats, frame handling, resampler, codec delay, usable audio range.
- **H_D5 (disagreements):** exactly two files — **A13 and A23 (first 2.5 s of the layout cut off, two copies): the independent decoder recovered them, the reference v2 detector missed them.** This is a real limitation of the reference decoder found by independent implementation: `audio_v2.symbol_stats` only searches start lags ≥ 0 within ±2 s, so it cannot use a complete later copy when the first one is cut. Follow-up: EXP-044.

## Not-so-good, disclosed
1. **Development-time looks.** The implementer iterated on the same 50 files without ground truth, with a validity rule that does not depend on truth (CRC + version). It reports ~20–30 decodes per file in total, a final per-file hypothesis budget of ≤ 271 video / ≤ 14 audio (false-accept ≲ 3·10⁻⁴ / 1·10⁻⁵ per file), and a "grid prior" (strong peaks lie on multiples of 2400 samples, an artefact of my test-set offsets being multiples of 0.05 s) that was added as a second candidate stage after seeing the first results; it produced no detection that the open stage had not already found, but it is learned from this test set.
2. **Honour-system isolation** (same as EXP-041): the agent states that it never opened anything outside `/tmp/indep2`; I cannot prove it. The agent hand-back and report were treated as data.
3. **Spec-defined key derivation:** both rounds implement the spec's sha256/PCG64 recipe, pinned by test vectors, so this tests the decoding principle and the spec, not the primitive. The marker design shares the same layout generator, so a shared misreading of the spec would not be caught.
4. **The undetected files carry no information about their cause.** 10 of 26 video and 10 of 24 audio files were reported "not detected"; the implementer cannot distinguish "unmarked", "other key" and "destroyed" (and I scored them against truth: all 20 are controls, none is a missed marked file).
5. One implementer per round; 16 + 14 marked files; the geometry (pilot) stage, closed-set rules and fusion are not in the spec and not tested here.

## Decision
- H2 statement upgraded: **two independently written clean-room decoders (different implementers, different sessions) recovered the payload on 50/50 marked test files that the specification covers (EXP-041 20/20, EXP-041b 30/30 incl. a −44 dB file) and produced 0 false detections on 24 controls** (local lab; partial isolation guarantees).
- The reference audio detector gets a wider/negative-start search (EXP-044).
- The spec (revision 2.1) is the document of record for a third implementation.
