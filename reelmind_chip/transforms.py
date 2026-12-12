"""Catalogue of platform-style re-processing steps implemented with ffmpeg.
These are ILLUSTRATIVE stand-ins documented in EXPERIMENT_PROTOCOL.md; they are NOT claimed to replicate Instagram's pipeline."""
import os, subprocess, tempfile
from dataclasses import dataclass

X264 = lambda crf: ("-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", "-an")
ABR = lambda b, m, buf: ("-c:v", "libx264", "-preset", "medium", "-b:v", b, "-maxrate", m, "-bufsize", buf, "-g", "60", "-pix_fmt", "yuv420p", "-an")
SCALE75 = "scale=trunc(iw*0.75/2)*2:trunc(ih*0.75/2)*2:flags=bicubic"


@dataclass(frozen=True)
class Transform:
    name: str
    description: str
    args: tuple          # tuple of ffmpeg output-option tuples; each is one encode step applied in sequence


def _t(name, desc, *steps):
    return Transform(name, desc, tuple(steps))


CATALOG = {t.name: t for t in [
    _t("none", "No re-processing (detect directly in the exported marked file)", ("-c:v", "copy", "-an")),
    _t("x264_crf23", "Re-encode H.264 CRF 23, preset medium, yuv420p", X264(23)),
    _t("x264_crf28", "Re-encode H.264 CRF 28, preset medium, yuv420p", X264(28)),
    _t("x264_crf33", "Re-encode H.264 CRF 33, preset medium, yuv420p", X264(33)),
    _t("x264_crf28_twice", "Two consecutive H.264 CRF 28 re-encodes (recompression chain)", X264(28), X264(28)),
    _t("x265_crf28", "Re-encode H.265/HEVC CRF 28, preset medium", ("-c:v", "libx265", "-preset", "medium", "-crf", "28",
                                                               "-pix_fmt", "yuv420p", "-x265-params", "log-level=error", "-an")),
    _t("scale_0.75", "Downscale to 75% (bicubic) then H.264 CRF 23; detector rescales to the canonical canvas",
       ("-vf", SCALE75) + X264(23)),
    _t("fps_24", "Frame-rate conversion to 24 fps then H.264 CRF 23", ("-vf", "fps=24") + X264(23)),
    _t("crop_5_3", "Crop 16 px (offset x=5,y=3, exact) then H.264 CRF 23; detector searches block alignment",
       ("-vf", "crop=iw-16:ih-16:5:3:exact=1") + X264(23)),
    _t("x264_crf36", "Re-encode H.264 CRF 36 (heavy compression)", X264(36)),
    _t("scale75_crf28", "Downscale 75% (bicubic) then H.264 CRF 28 (no fps change)", ("-vf", SCALE75) + X264(28)),
    _t("fps24_crf28", "Frame-rate conversion to 24 fps then H.264 CRF 28 (no rescale)", ("-vf", "fps=24") + X264(28)),
    _t("scale_0.5_crf23", "Downscale to 50% (bicubic) then H.264 CRF 23", ("-vf", "scale=trunc(iw*0.5/2)*2:trunc(ih*0.5/2)*2:flags=bicubic") + X264(23)),
    _t("scale_0.667_crf28", "Downscale to 2/3 (e.g. 1080x1920 -> 720x1280) then H.264 CRF 28",
       ("-vf", "scale=trunc(iw*2/3/2)*2:trunc(ih*2/3/2)*2:flags=bicubic") + X264(28)),
    _t("abr_720w_1500k", "Portrait 1080x1920 -> 720x1280, H.264 one-pass ABR 1500k (maxrate 1800k, bufsize 3000k), GOP 60",
       ("-vf", "scale=720:1280:flags=bicubic") + ABR("1500k", "1800k", "3000k")),
    _t("abr_720w_800k", "Portrait -> 720x1280, H.264 ABR 800k (maxrate 1000k, bufsize 2000k)",
       ("-vf", "scale=720:1280:flags=bicubic") + ABR("800k", "1000k", "2000k")),
    _t("abr_540w_800k", "Portrait -> 540x960, H.264 ABR 800k (maxrate 1000k, bufsize 2000k)",
       ("-vf", "scale=540:960:flags=bicubic") + ABR("800k", "1000k", "2000k")),
    _t("abr_360w_400k", "Portrait -> 360x640, H.264 ABR 400k (maxrate 500k, bufsize 1000k)",
       ("-vf", "scale=360:640:flags=bicubic") + ABR("400k", "500k", "1000k")),
    _t("x264_crf38", "Re-encode H.264 CRF 38, preset medium, yuv420p (very harsh)", X264(38)),
    _t("scale_360w_crf15", "Portrait -> 360x640 with near-transparent H.264 CRF 15 (isolates the resolution loss from bitrate)",
       ("-vf", "scale=360:640:flags=bicubic") + X264(15)),
    _t("abr_360w_1500k", "Portrait -> 360x640, H.264 ABR 1500k (maxrate 1800k, bufsize 3000k): low resolution, high bitrate",
       ("-vf", "scale=360:640:flags=bicubic") + ABR("1500k", "1800k", "3000k")),
    _t("abr_720w_400k", "Portrait -> 720x1280, H.264 ABR 400k (maxrate 500k, bufsize 1000k): high resolution, low bitrate",
       ("-vf", "scale=720:1280:flags=bicubic") + ABR("400k", "500k", "1000k")),
    _t("abr_540w_400k", "Portrait -> 540x960, H.264 ABR 400k (maxrate 500k, bufsize 1000k)",
       ("-vf", "scale=540:960:flags=bicubic") + ABR("400k", "500k", "1000k")),
    _t("scale_720x1280_crf23", "Portrait -> 720x1280 (exact 9:16) then H.264 CRF 23", ("-vf", "scale=720:1280:flags=bicubic") + X264(23)),
    _t("scale_480x854_crf23", "Portrait -> 480x854 (aspect error +0.08 % vs 9:16, a common rounded ladder size) then H.264 CRF 23", ("-vf", "scale=480:854:flags=bicubic") + X264(23)),
    _t("scale_352x626_crf23", "Portrait -> 352x626 (aspect error +0.04 %) then H.264 CRF 23", ("-vf", "scale=352:626:flags=bicubic") + X264(23)),
    _t("scale_480x850_crf23", "Portrait -> 480x850 (aspect error -0.39 %: an off-ladder deliberately mismatched size) then H.264 CRF 23", ("-vf", "scale=480:850:flags=bicubic") + X264(23)),
    _t("combo_scale_fps_crf28", "Downscale 75% + 24 fps + H.264 CRF 28", ("-vf", SCALE75 + ",fps=24") + X264(28)),
]}


def apply(t: Transform, src: str, dst: str):
    cur, tmps = src, []
    try:
        for i, step in enumerate(t.args):
            last = i == len(t.args) - 1
            out = dst
            if not last:
                fd, out = tempfile.mkstemp(suffix=".mp4", dir=os.path.dirname(dst) or None)
                os.close(fd); tmps.append(out)
            r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y", "-i", cur, *step, out],
                               capture_output=True, text=True)
            if r.returncode:
                raise RuntimeError(f"transform {t.name} failed: {r.stderr[-500:]}")
            cur = out
    finally:
        for f in tmps:
            if os.path.exists(f):
                os.remove(f)
