"""Per-video strength/floor selection by local preflight (a lab procedure, not a platform predictor).
Walk a ladder of (alpha, floor) settings ordered by increasing visual cost; the first setting whose marked EXCERPT is recovered
exactly after every preflight re-encode is the 'first pass'. EXP-002 showed that the minimal passing setting generalises poorly
to other segments, so the recommended setting is one rung above it (margin). If no rung passes, the video is reported as not
safely markable with this method."""
from . import cli

LADDER = ((6.0, 0.05), (8.0, 0.05), (8.0, 0.35), (10.0, 0.05), (12.0, 0.35))          # validated on 3-s excerpts (EXP-011)
LADDER_LONG = ((4.0, 0.05), (5.0, 0.05), (6.0, 0.05), (8.0, 0.05), (8.0, 0.35), (12.0, 0.35))   # 12-s clips (EXP-015/016)
# The chosen setting is only guaranteed against the profiles you list: EXP-015 (no profile as harsh as crf36) lost crf36, and EXP-016 (crf36 listed)
# lost crf38. List the harshest delivery you need to survive; weaker-than-listed margin is traded away for visual quality.


def autotune(src, key, start=0.0, duration=3.0, ladder=LADDER, profiles=cli.PREFLIGHT_PROFILES, margin=1, n_pos=10, band="mid"):
    trace = []
    first = None
    for i, (alpha, floor) in enumerate(ladder):
        r = cli.preflight(src, key, alpha, floor, start, duration, profiles, n_pos=n_pos, band=band)
        trace.append({"alpha": alpha, "floor": floor, "all_exact": r["all_exact"], "per_profile": {k: v for k, v in r.items() if isinstance(v, dict)}})
        if r["all_exact"]:
            first = i
            break
    if first is None:
        return {"status": "unsafe", "first_pass": None, "chosen": None, "trace": trace}
    j = min(first + margin, len(ladder) - 1)
    return {"status": "ok", "first_pass": {"alpha": ladder[first][0], "floor": ladder[first][1]},
            "chosen": {"alpha": ladder[j][0], "floor": ladder[j][1]}, "margin_applied": j - first, "trace": trace}
