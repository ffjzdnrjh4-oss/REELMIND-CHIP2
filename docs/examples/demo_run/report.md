# REELMIND PROFILE COMPILER — отчёт по заданию RM-20261213-052208-043c

**Результат: ПРОВЕРЕНО** — маркер обнаружен независимым декодером, id совпадает с заданием.  
Content ID: `237132840` · статус: `verified` · кодер 0.1.0 (66a01f6f20, dirty=False)

## Видео
720x1280 (9:16, portrait), 30.00 fps, 12.00 с, 360 кадров, h264; аудио aac 48000 Гц 12.0 с

## Выбранная конфигурация чипа
- **video.strength/floor** = `[8.0, 0.05]` — chip defaults unless overridden on the command line (cli.DEFAULT; docs/MARKER_SPECIFICATION.md)
- **audio** = `{"enabled": true, "mode": "auto", "db": "auto (closed-loop on the first 14 s; may refuse an UNSUITABLE host)", "codec_out": "aac 128k", "reason": "audio present and long enough"}` — audio marker only when >= 10.4 s of audio exists (otherwise cli raises) (EXP-034/036/040; cli._mux_marked_audio)
- **pilots** = `{"enabled": false, "reason": "off (opt-in: pilots cost visibility proxy and file size)"}` — pilots are opt-in; auto picks the measured amplitude for the clip length (EXP-043/046/048; unvalidated visibility proxy)
- **export** = `{"container": "mp4 (+faststart)", "video_codec": "libx264", "crf": 18, "preset": "medium", "pix_fmt": "yuv420p", "audio": "aac 128k (marked)"}` — encoder defaults (video_io.write_video) (crf 18 is the chip's default; a lower crf costs size, a higher one weakens the marker)
- **target_profile -> marker** = `null` — no rule: no experiment links audience answers to any marker parameter, so none is applied (the profile is stored as metadata and used for validation only; the 28-bit id is linked to it via registry.json, not via the payload)

## Проверки результата
| проверка | итог | обязательная | детали |
|---|---|---|---|
| source_file_unchanged | OK | да | `{"sha256": "0673bfab7d292d19622219561c5d8b558b9816ad68fea4a576cab4cae430b1f9"}` |
| output_decodable | OK | да | `"720x1280, 360 frames, 12.00 s"` |
| frame_size_preserved | OK | да | `{"output": [720, 1280], "expected": [720, 1280]}` |
| frame_count_preserved | OK | да | `{"output": 360, "source": 360}` |
| duration_preserved | OK | да | `{"output_s": 12.0, "source_s": 12.0}` |
| audio_stream_present | OK | да | `{"source": "aac", "output": "aac"}` |
| audio_duration_preserved | OK | да | `{"output_s": 11.989, "source_s": 12.0}` |
| quality_psnr | OK | да | `{"psnr_db": 44.425431, "min": 35.0}` |
| quality_ssim | OK | да | `{"ssim": 0.994118, "min": 0.95}` |
| size_ratio | OK | нет | `{"output_over_source": 1.25, "warn_above": 3.0}` |
| chip_blind_decode | OK | да | `{"content_id": 237132840, "mean_abs_z": 51.26}` |
| chip_payload_crc_and_id | OK | да | `{"decoded": 237132840, "job": 237132840, "crc": "checked inside the decoder (CRC-16 + version)"}` |
| chip_closed_set | OK | да | `{"id": 237132840, "accepted": true, "score": 5535.6, "threshold": 431.4}` |
| independent_video_decode | OK | да | `{"detected": true, "content_id": 237132840, "job": 237132840, "decoder": "clean-room (EXP-041b)"}` |
| independent_audio_decode | OK | да | `{"detected": true, "content_id": 237132840, "job": 237132840}` |
| chip_audio_decode | OK | да | `{"detected": true, "content_id": 237132840, "mean_abs_z": 4.75}` |
| negative_control_chip | OK | да | `{"detected": false, "closed_set_accepted": false}` |
| negative_control_independent | OK | да | `{"detected": false, "version": 15, "content_id": null, "frames": 360}` |
| robustness_x264_crf33 | OK | нет | `{"detected": true, "id_ok": true, "closed_set_ok": true, "mean_abs_z": 21.12, "sec": 10.9}` |
| robustness_scale75_crf28 | OK | нет | `{"detected": true, "id_ok": true, "closed_set_ok": true, "mean_abs_z": 25.6, "sec": 10.7}` |

## Файл
`t12_marked.mp4` — 7.90 МБ (1.25× от исходника), sha256 `ccd71bd4e7d2c010…`

## Время
analyse_s=0.98, embed_s=36.13, verify_s=56.13, total_s=93.31, wall_s=93.31
t_integrity_s=3.34, t_chip_decode_s=8.53, t_independent_s=8.4, t_chip_audio_s=1.98, t_negative_control_s=12.28

## Границы
- Local laboratory evidence only (H0-H2): the marker was embedded and read back by local decoders.
- Nothing here shows that Instagram/Meta reads, ingests, or ranks on the marker (H3-H5 untested); a local decode is not platform recognition.
- The Target Profile is stored as metadata and checked for consistency; it does not change the marker or the payload.
- Platform re-encoding is unknown: robustness proxies (if requested) are local ffmpeg re-encodes, not Instagram's pipeline.
- Perceptual impact is unmeasured on humans (PSNR/SSIM are sanity guards); the human viewing test remains a separate stage.
