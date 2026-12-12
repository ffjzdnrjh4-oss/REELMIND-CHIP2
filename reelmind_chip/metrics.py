"""Quality / error metrics. PSNR and SSIM are objective PROXIES: they do not establish human imperceptibility."""
import re, subprocess
import numpy as np


def psnr(a, b):
    mse = np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2)
    return float("inf") if mse == 0 else 10 * np.log10(255.0 ** 2 / mse)


def ber(a, b):
    return float(np.mean(np.asarray(a) != np.asarray(b)))


def compare(ref, dist):
    """ffmpeg PSNR/SSIM (Y channel) of dist against ref; videos must have equal size and frame count."""
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-i", dist, "-i", ref, "-lavfi",
           "[0:v]split[a][a2];[1:v]split[b][b2];[a][b]psnr;[a2][b2]ssim", "-f", "null", "-"]
    err = subprocess.run(cmd, capture_output=True, text=True).stderr
    p = re.search(r"PSNR y:(\S+) u:(\S+) v:(\S+) average:(\S+)", err)
    s = re.search(r"SSIM Y:(\S+) .*?U:(\S+) .*?V:(\S+) .*?All:(\S+)", err)
    if not (p and s):
        raise RuntimeError("could not parse ffmpeg metrics: " + err[-400:])
    f = lambda x: float("inf") if x == "inf" else float(x)
    return {"psnr_y": f(p.group(1)), "psnr_avg": f(p.group(4)), "ssim_y": float(s.group(1)), "ssim_all": float(s.group(4))}
