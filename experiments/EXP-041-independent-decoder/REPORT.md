# EXP-041 — Independent clean-room decoders (video luma marker + audio marker)

**Evidence scope:** local lab. Moves the H2 gate ("an independent decoder recovers the payload") from *our own detectors only* to *a separately written decoder, built from a written specification only, recovered the payload on a blinded test set*. **H3–H5: NOT TESTED.** Nothing here says anything about Instagram.

Pre-registration: `config.json` (committed before the implementer was started and before any result existed). Scoring: `score.py` → `results.json`, `results-table.md`. Independent code and the implementer's own report: `independent/`. Sealed truth (ids, true keys, conditions; all synthetic test values): `truth.json`.

## Protocol (as run)

1. `make_testset.py` produced 24 files from local corpus sources (media are **not** in the repo): 12 marked video (5 source windows × none/crf28/crf33/crf36/scale75+crf28/ABR 800k/fps24+crf28), 1 unmarked video control, 1 video marked with a different key than the one given; 8 marked audio (6 hosts × −20/−26/−32 dB × none/aac64/aac128/mp3_64), 1 unmarked audio control, 1 audio marked with a different key. Ids and true keys were sealed outside the implementer's reach; the manifest gave the implementer a key and canvas per file.
2. An agent with no access to this conversation was given **only** `docs/CLEAN_ROOM_SPEC.md` (revision 1), the 24 files + manifest, Python/numpy/ffmpeg. It was told not to read `reelmind_chip/`, the experiments, or the sealed truth, and to report every ambiguity or error in the spec.
3. Only after it finished were the reference decoders run on the same files and everything scored against the sealed truth.

Compliance checks I could run: grep of the decoders and the report for `reelmind`, `/home/user`, `indep_truth`, `aud_corpus`, `/tmp/exp`, network libraries: **no hits**; the decoders are ~400 lines of self-contained code (plus exploration scripts in `independent/decoders/`, kept for transparency). The implementer states it never opened the forbidden paths. **That statement is an honour-system claim; I cannot prove it.**

## Results (exact id recovery; full table in `results-table.md`)

| | independent | reference (project decoder) |
|---|---|---|
| video, marked (12) | **12/12** | 12/12 |
| audio, marked (8) | **8/8** | v2: 8/8 (v1: 6/8) |
| controls (4: unmarked + wrong key, video and audio) | **0 false detections** | 0 |
| wrong-id detections on marked files | 0 | 0 |

Hypotheses (pre-registered thresholds):
- **H_C1 (video ≥ 80% of the reference's recoveries and ≥ 8/12): supported** — 12/12.
- **H_C2 (0 detections on controls): supported** — 0/4. Caveat: see blinding below.
- **H_C3 (audio ≥ 60% of the reference v2's recoveries): supported** — 8/8.
- **H_C4 (spec completeness, descriptive):** no numeric test vector disagreed with the text (payload + CRC 0x9643, 108 coded bits, Viterbi round trip, 16×16 and 128×64 layouts, burst_0 / burst_9). The implementer listed 12 ambiguities/omissions; every one is now addressed in `docs/CLEAN_ROOM_SPEC.md` revision 2 (§5), each checked against the reference code. Main ones: no embed-level/end-to-end vector for either channel (u = row / v = column and the audio sign convention could only be confirmed by decoding the real files); audio offsets, repeat periodicity and truncation not stated; luma range not stated; block gain `g` not decodable; no usable null for the video baseline z on static content; band edges, envelope window and Viterbi termination not stated; no DCT vector.
- **H_C5 (disagreements, descriptive):** none — both decoders recovered exactly the same 20 files and no others.

## What this does and does not show

Shows:
- The signal definition in the spec is sufficient for someone else to rebuild a decoder, and that decoder recovers the exact 28-bit id after crf28/33/36 H.264, 75% down-scaling with re-encode, ABR 800 kbit/s, 24 fps conversion, and AAC 64/128, MP3 64 coding at the tested levels. It is **not** a rediscovery of our own code's bugs: it matched the reference on every file in both directions.
- The video baseline statistic alone sufficed: the implementer did not need its fancier statistics (cosine-normalised, temporal average) or the crop search on any file.

Does not show (limits, all of which I consider material):
1. **Blinding is partial.** `manifest.json` gave the keys `indep-wrong-V14` and `indep-wrong-A10`, so the two wrong-key files were identifiable as controls (the implementer says it did not use this; its decoders treat every file identically and run the same CRC rule). The unmarked controls V13/A09 carried a normal-looking key. Only 4 control files exist: a false-accept *rate* cannot be estimated from 0/4. The CRC-16 + version gate gives ~2⁻²⁰ per decoded hypothesis; the implementer's optional crop search (~1000 hypotheses) would give ~1e-3 per file, but it was never needed.
2. **Same-spec circularity.** The key→layout derivation (sha256 → PCG64 permutation/signs) and the burst generation are *part of the spec*, pinned by test vectors, so the implementer reproduced them by design. This tests the decoding principle and the spec's completeness, not the cryptographic or statistical quality of the key-derivation primitive.
3. **One implementer, one session, 12 + 8 marked files.** The weakest video file (V07, crf36) was recovered with a valid CRC while only 81% of the baseline symbol signs agreed with the Viterbi codeword — a thin margin, not a comfortable one.
4. **Audio offset/repeat logic untested blind.** Every marked audio file started at sample 0 with exactly one copy (a test-set design weakness, noted by the implementer). The implementer's own synthetic embeds with offsets +1.7/−1.0/−1.3/−2.0/−0.5 s and repeats decoded at −34/−30 dB, but that is the implementer's tests of its own embedder, not a blinded check of the reference embedder.
5. **The independent audio decoder is weaker at low level.** On the implementer's synthetic host it failed at −40 dB (MP3 64k) and −44 dB (AAC 64k) and decoded at ≥ −34 dB; the reference v2 non-coherent detector decodes 30/35 codec-panel cells at −44 dB (EXP-036). The test files (−20…−32 dB) were above this limit. "Independent decoder agrees" therefore applies to the tested levels, not to the project's lowest operating levels.
6. **Not covered:** the pilot-constellation geometry stage, closed-set (codebook) acceptance, joint audio+video fusion (all reference-only; the clean-room spec does not describe them), time-scale tampering, and any platform processing.

## Decision

- Upgrade the evidence statement from "H2 partial (own detectors)" to "**H2: independently written clean-room decoders recovered the payload on 20/20 marked test files and 0/4 controls (local lab; single implementer; partial blinding)**". Keep H2 labelled PARTIAL for the lowest-level audio operating points and for geometric conditions.
- Specification revision 2 is the document of record for a second implementation; its §5 lists what is *not* pinned down.
- Follow-ups that would strengthen this (not done): a second, truly independent implementer with the key list withheld (no wrong-key hints), test files with non-zero audio offsets and repeats, a larger set of unmarked controls, and an end-to-end embed vector.
