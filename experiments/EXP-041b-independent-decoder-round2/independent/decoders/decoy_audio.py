import sys, json
sys.path.insert(0, "/tmp/indep2/decoders")
from audio_final import *
man = json.load(open("/tmp/indep2/testset/manifest.json"))
keys = [a["key"] for a in man["audio"]]
n = 0; fa = 0
res = {}
for i, a in enumerate(man["audio"]):
    dk = keys[(i + 7) % len(keys)]
    r = decode_audio_file("/tmp/indep2/testset/" + a["file"], dk)
    n += r["n_hyps"]; fa += r["n_valid"]
    res[a["file"]] = dict(decoy_key=dk, n_hyps=r["n_hyps"], n_valid=r["n_valid"], ids=r["ids"], top_Ez=[f["Ez"] for f in r["info"]["families"]])
    print(a["file"], "decoy detected", r["detected"], "n_hyps", r["n_hyps"], "valid", r["n_valid"], "topEz", [round(f["Ez"], 1) for f in r["info"]["families"]], flush=True)
print("TOTAL decoy hypotheses", n, "valid", fa)
json.dump(res, open("/tmp/indep2/work/decoy_audio.json", "w"), indent=1)
