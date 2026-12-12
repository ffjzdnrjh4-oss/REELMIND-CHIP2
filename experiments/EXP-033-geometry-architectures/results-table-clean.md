# EXP-033b — clean re-run of cockatoo@5 pooled with the unaffected EXP-033 rows (auto-generated)

Core set: hflip, rot180, rot90, rot_p2, rot_m5, scale0.8_pad, zoom1.25, crop916, screen_record

| arm | original rows without cockatoo@5: exact / closed | clean cockatoo@5: exact / closed | pooled: exact / closed |
|---|---|---|---|
| base | 0/44 / 0/44 | 0/9 / 0/9 | 0/53 / 0/53 |
| pilot1.0 | 44/44 / 44/44 | 9/9 / 9/9 | 53/53 / 53/53 |
| pilot1.5 | 44/44 / 44/44 | 9/9 / 9/9 | 53/53 / 53/53 |
| tile | 17/44 / 17/44 | 5/9 / 5/9 | 22/53 / 22/53 |

Controls in the clean rows: 8 unmarked decodes, accepted 0; extra-decoy null accepts 0/16.

Clean cockatoo@5 per-transform exact (pilot1.5): none=1, hflip=1, rot180=1, rot90=1, rot_p2=1, rot_m5=1, scale0.8_pad=1, zoom1.25=1, crop916=1, screen_record=1, scale0.6=1, rot3_s0.9_crf30=1, mirror_s0.75_crf33=0

Visibility proxies (clean cockatoo@5): base: psnr_y=40.5, watson_D_mean=3.65, watson_D_p95=11.3, size_ratio=2.68; pilot1.0: psnr_y=37.5, watson_D_mean=6.93, watson_D_p95=17.7, size_ratio=3.61; pilot1.5: psnr_y=35.4, watson_D_mean=9.96, watson_D_p95=24.1, size_ratio=3.93; tile: psnr_y=40.5, watson_D_mean=3.64, watson_D_p95=11.3, size_ratio=2.66
