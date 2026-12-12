import sys, json, time
sys.path.insert(0, "/tmp/indep/decoders")
from video_decoder import decode_video
from audio_decoder import decode_audio
man = json.load(open("/tmp/indep/testset/manifest.json"))
which = sys.argv[1]
res = []
for e in man[which]:
    t = time.time()
    p = "/tmp/indep/testset/" + e["file"]
    if which == "video":
        ok, cid, note = decode_video(p, e["key"], e["canvas"][0], e["canvas"][1])
    else:
        ok, cid, note = decode_audio(p, e["key"], e["sample_rate_hz"])
    res.append({"file": e["file"], "detected": bool(ok), "content_id": cid, "notes": note})
    print(res[-1], "t=%.1f" % (time.time() - t), flush=True)
json.dump(res, open("/tmp/indep/work/res_%s.json" % which, "w"), indent=1)
