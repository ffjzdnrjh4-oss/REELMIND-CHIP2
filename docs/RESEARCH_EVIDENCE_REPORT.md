# Research evidence report — status 2026-12-12

## Evidence ladder (current)
| gate | status | basis |
|---|---|---|
| H0 marker encoded | VERIFIED | EXP-001..008, detector independent of embedder, 30 tests |
| H1 survives export | PARTIAL | generic ffmpeg CRF/scale/fps and ABR 9:16 profiles down to 540x960@800k (EXP-001/003/005/007); fails at 360x640@400k, at low alpha, and on smooth content |
| H2 independent decode | PARTIAL | own detector only; no third-party tool |
| H3 platform ingestion | NOT TESTED; no documented mechanism found | META-010/011 |
| H4 controlled effect | NOT TESTED | — |
| H5 repeatable | NOT TESTED | — |

## Confirmed lab findings (one real 38.8 s source video plus synthetic/derived content; generic ffmpeg x264, not Instagram's pipeline)
1. Spread-spectrum luma marker with rate-1/2 convolutional FEC and CRC-16: exact recovery 12/12 per content at alpha 8 for CRF33, 0.75x+CRF28, CRF36; paired FEC gain McNemar p=1e-5 at alpha 5 (EXP-003).
2. Dev-selected "minimal" strength (alpha 5) did not generalise to held-out segments (4/16): strength must be chosen with margin and per content (EXP-002).
3. QIM is more fragile to scaling than SS at equal visual cost (EXP-001/002).
4. Inverse-energy detector weighting does not help (EXP-003). Mask floor 0 does not reduce size (EXP-004).
5. Content limits: gradients (smooth) fail below floor 0.35 and are marginal there; high-frequency noise inflates size 6x (EXP-005/006). A per-video preflight is therefore required.
6. Delivery-profile survival: 9:16 1080x1920 to 720x1280@1500k/800k and 540x960@800k 8/8; 360x640@400k 0/8, scale and bitrate confounded (EXP-007).
7. Content signatures (visual DCT-hash, audio fingerprint) separate 12 segments perfectly under 6/4 transforms; hashing a signature into an id is unstable, so the id is a registry key (EXP-008; one video, coarse).
8. Starved delivery is bitrate-driven (EXP-010) and clip length compensates (EXP-013: 12-s clips pass 400 kbit/s profiles); alpha 5-6 suffices on 12-s clips (EXP-014).
9. Crop/pad up to 21 px recovered 84/84 by a signed alignment search; any scale mismatch >= 0.3 % is fatal (EXP-012).
10. Preflight autotune chooses per-video strength and refuses unmarkable content but is limited by the harshest listed profile (EXP-011/015/016).
11. Controls: no false detection in 0/176 unmarked and 0/1408 wrong-key decodes in EXP-002 and in later experiments; EXP-009 tests the decision rule against a Gaussian null (see its REPORT).

## Literature position (sources actually opened: see register)
Video Seal (WM-001) reports compression-averaged bit accuracy 0.85 at 96 bits and cautions that PSNR/SSIM/VMAF do not capture video artifacts; not comparable numerically to our 48-bit FEC results and not run here (needs torch+weights, no approval). Pixel Seal (WM-002) abstract only. The 12-paper review in `PROJECT_RESEARCH_AUDIT.md` covers recommender context.

## Not established
Imperceptibility (no human test, no VMAF); behaviour under Instagram's real transcode; geometry (pad/crop/offset/rotation); screen recording; audio channel; multi-video generality; any platform reading or ranking effect.
