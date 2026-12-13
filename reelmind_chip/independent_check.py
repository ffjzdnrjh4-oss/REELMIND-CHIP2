"""Run the clean-room decoders (experiments/EXP-041b-independent-decoder-round2/independent/decoders) on a file.

Those decoders were written from docs/CLEAN_ROOM_SPEC.md by someone who never saw the chip code (EXP-041/041b). They share NOTHING with the chip's
detector except the specification, so a payload recovered by them is evidence that the file carries the specified signal, not merely that the chip
agrees with itself. They run in a separate interpreter (`python3 -I`, no chip modules on the path); the key goes through the environment, never argv.
Local-lab evidence stage H2 only."""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DECODERS = os.path.normpath(os.path.join(HERE, "..", "experiments", "EXP-041b-independent-decoder-round2", "independent", "decoders"))


def available():
    return all(os.path.isfile(os.path.join(DECODERS, f)) for f in ("common.py", "video_decoder.py", "video_decoder2.py", "audio_final.py"))


def run(path, key, canvas, audio=False, timeout=1800):
    """-> {"video": {...}, "audio": {...}|None} or {"error": "..."}; never raises for a decoder failure (the caller treats that as 'not verified')."""
    if not available():
        return {"error": f"clean-room decoders not found at {DECODERS}"}
    cmd = [sys.executable, "-I", os.path.abspath(__file__), DECODERS, path, str(int(canvas[0])), str(int(canvas[1])), "1" if audio else "0"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env={**os.environ, "REELMIND_KEY": key})
    except subprocess.TimeoutExpired:
        return {"error": "independent decoder timed out"}
    if r.returncode != 0:
        return {"error": "independent decoder failed: " + (r.stderr.strip().splitlines() or ["?"])[-1][:300]}
    try:
        return json.loads(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"error": "independent decoder gave no JSON"}


def _main(decoders, path, W, H, want_audio):
    sys.path.insert(0, decoders)
    key = os.environ["REELMIND_KEY"]
    import io, contextlib
    out = {"video": None, "audio": None}
    with contextlib.redirect_stdout(io.StringIO()):                    # the decoders print progress
        from common import decode_symbols
        from video_decoder2 import video_stats_multi, variants_z
        acc, nfr = video_stats_multi(path, key, int(W), int(H))
        ok, ver, cid, _bits = decode_symbols(variants_z(acc)["norm_0"])
        out["video"] = {"detected": bool(ok), "version": int(ver), "content_id": int(cid) if ok else None, "frames": int(nfr)}
        if want_audio == "1":
            from audio_final import decode_audio_file
            r = decode_audio_file(path, key)
            out["audio"] = {"detected": bool(r["detected"]), "content_id": r["content_id"], "valid_hypotheses": int(r["n_valid"]), "ids": [int(i) for i in r["ids"]]}
    print(json.dumps(out))


if __name__ == "__main__":
    _main(*sys.argv[1:6])
