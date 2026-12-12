import sys, json, time
sys.path.insert(0, "/tmp/indep/decoders")
from audio_decoder import decode_audio
man = json.load(open("/tmp/indep/testset/manifest.json"))
for e in man["audio"]:
    t = time.time()
    ok, cid, note = decode_audio("/tmp/indep/testset/" + e["file"], e["key"], e["sample_rate_hz"])
    print(e["file"], ok, cid, note, "t=%.1f" % (time.time() - t), flush=True)
