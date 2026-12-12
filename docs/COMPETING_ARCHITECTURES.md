# COMPETING ARCHITECTURES — status matrix

Only measured cells carry numbers; everything else is stated as not tested. Method background (spread spectrum, QIM, DCT-domain embedding, neural watermarking) is from prior knowledge and is **unverified against sources in this session**; the literature scan is outstanding (see HANDOFF).

| Architecture | Idea | Implemented | Imperceptibility | Detectability (own decoder) | Robustness | Platform effect |
|---|---|---|---|---|---|---|
| **A** Semantic Content Layer | Structured description (topic, objects, speech, on-screen text, audio, timeline) to improve content clarity | Not implemented (no OCR/ASR/embedding tools installed) | n/a | n/a | n/a | NOT TESTED |
| **B1** DCT spread-spectrum watermark | Invisible luma payload | **Yes** | PSNR_Y 41.4 dB, SSIM 0.954 (proxy only), +34% size | exact 16/16 on all 10 transforms | best in EXP-001 | NOT TESTED (H3+) |
| **B2** Dithered QIM watermark | Same, lattice quantisation | **Yes** | PSNR_Y 43.2 dB, SSIM 0.953, +24% size | 16/16 on 8 of 10; 8/16 CRF33; 0/16 combo | weaker | NOT TESTED |
| B3 Neural watermark (e.g. learned encoder/decoder) | Learned embedding; published baseline Video Seal (WM-001: 96 bit, PSNR 48 dB, combined-transform bit acc. 0.73 on SA-V; not comparable to EXP-001) | No (needs torch, weights/licence review, user approval) | — | — | — | Literature only |
| B4 Audio watermark | Payload in audio | No | — | — | — | — |
| **C** Multimodal semantic signature | Versioned fingerprint of visual+audio+text+timeline with integrity check; could supply the 28-bit id | No (design only) | n/a | n/a | n/a | NOT TESTED |
| **D** Hybrid (C id carried by B1) | Content fingerprint linked to watermark | No | — | — | — | NOT TESTED; must beat B1 alone to be kept |
| **E** Alternatives | e.g. standard provenance metadata (C2PA/IPTC) as a *documented* channel; clearer content/captions/on-screen text; audio cues | Not implemented. **Checked against Meta docs (META-010/011):** C2PA/IPTC is documented only as an AI-generation *label* signal for images; video from other companies is not yet read; no ranking use stated. Not applicable to our goal without misdescribing real footage as AI-generated (which we will not do). | — | — | — | Documented channel for our purpose: **none found** |

Current ranking (engineering only, not a platform claim): B1 > B2 on local robustness; both unproven for imperceptibility and platform use. Selection by total evidence is **not yet possible** because H3/H4 have no data.
