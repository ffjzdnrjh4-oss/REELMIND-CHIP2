"""Final audio pipeline: scan -> candidate lag families -> copy-set hypotheses -> CRC-gated decision."""
import sys, json, time
import numpy as np
sys.path.insert(0, "/tmp/indep2/decoders")
from audio_decoder import *

GRID = 2400          # 50 ms: observed grid of strong peaks (stage-2 prior, see report)


def pick_families(E, lo, K, exclude_taus=(), mask_extra=0):
    """Take K peaks of E, killing each peak's whole family (tau + jP) +-2L."""
    E = E.copy()
    P = PER
    T = len(E)
    out = []
    for tau in exclude_taus:
        for j in range(-4, 5):
            a = tau + j * P - lo
            E[max(a - 2 * L, 0):max(min(a + 2 * L, T), 0)] = -1e9
    for _ in range(K):
        i = int(np.argmax(E))
        if E[i] < -1e8:
            break
        tau = i + lo
        out.append((tau, float(E[i])))
        for j in range(-4, 5):
            a = i + j * P
            E[max(a - 2 * L, 0):max(min(a + 2 * L, T), 0)] = -1e9
    return out


def copy_scores(scan, tau, jrange=range(-1, 4)):
    res = {}
    for j in jrange:
        v = scan.slot_values(tau, j)
        ok = ~np.isnan(v)
        n = int(ok.sum())
        if n < 10:
            continue
        sc = float(np.sum(np.minimum(v[ok] ** 2, scan.clip ** 2) - scan.clipmean) / np.sqrt(2 * n))
        res[j] = (sc, n)
    return res


def combine_z(scan, tau, js):
    zs = np.zeros(NSYM); ns = np.zeros(NSYM)
    for j in js:
        v = scan.slot_values(tau, j)
        ok = ~np.isnan(v)
        zs[ok] += v[ok]; ns[ok] += 1
    return np.where(ns > 0, zs / np.sqrt(np.maximum(ns, 1)), 0.0), ns


def hypotheses_for_family(scan, tau, stage, sel_thresh=3.0):
    tau = refine_tau(scan, tau)
    cs = copy_scores(scan, tau)
    hyps = []
    sets = []
    sel = tuple(sorted(j for j, (sc, n) in cs.items() if sc >= sel_thresh))
    if sel:
        sets.append(("sel", sel))
    if cs:
        best = max(cs, key=lambda j: cs[j][0])
        if (best,) not in [s for _, s in sets]:
            sets.append(("best", (best,)))
        allv = tuple(sorted(cs))
        if allv not in [s for _, s in sets]:
            sets.append(("all", allv))
    for name, js in sets:
        z, ns = combine_z(scan, tau, js)
        ok, ver, cid, bits = decode_symbols(z[8:])
        pre = float(z[:8][ns[:8] > 0].sum() / np.sqrt(max((ns[:8] > 0).sum(), 1)))
        hyps.append(dict(stage=stage, tau=int(tau), set=name, copies=list(js), valid=bool(ok), version=int(ver),
                         content_id=int(cid) if ok else None, pre_z=pre,
                         data_rms=float(np.sqrt(np.mean(z[8:] ** 2))), nslots=int((ns[8:] > 0).sum())))
    return hyps, cs, tau


def grid_candidates(E, lo, K, exclude_taus):
    """Stage 2: best K grid-aligned lags (multiples of GRID, +-4 samples codec slack)."""
    T = len(E)
    best = []
    taus = np.arange(-(PER // GRID) * GRID, T + lo, GRID)
    vals = []
    for t in taus:
        seg = E[max(t - 4 - lo, 0):max(t + 5 - lo, 0)]
        if len(seg) == 0 or seg.max() < -1e8:
            continue
        vals.append((float(seg.max()), int(t - 4 + np.argmax(seg))))
    vals.sort(reverse=True)
    out = []
    for v, t in vals:
        # skip anything in the same family as an already chosen / excluded tau
        fam = [e for e in list(exclude_taus) + [o[0] for o in out]
               if abs(((t - e + PER // 2) % PER) - PER // 2) <= 2 * L]
        if fam:
            continue
        out.append((t, v))
        if len(out) >= K:
            break
    return out


def decode_audio_file(path, key, K1=3, K2=3, verbose=False):
    t0 = time.time()
    x = load_audio(path)
    scan = AudioScan(x, key)
    E, lo = scan.lag_scan()
    good = E > -1e8
    med = float(np.median(E[good])); mad = float(1.4826 * np.median(np.abs(E[good] - med)))
    fams1 = pick_families(E, lo, K1)
    hyps = []
    info = dict(N=len(x), E_med=med, E_mad=mad, families=[], grid=[])
    used = []
    for tau, e in fams1:
        h, cs, tau_r = hypotheses_for_family(scan, tau, "open")
        hyps += h; used.append(tau_r)
        info["families"].append(dict(tau0=int(tau), tau=int(tau_r), Ez=(e - med) / mad,
                                     copy_scores={str(j): [round(a, 1), n] for j, (a, n) in cs.items()}))
    fams2 = grid_candidates(E, lo, K2, used)
    for tau, e in fams2:
        h, cs, tau_r = hypotheses_for_family(scan, tau, "grid")
        hyps += h
        info["grid"].append(dict(tau0=int(tau), tau=int(tau_r), Ez=(e - med) / mad,
                                 copy_scores={str(j): [round(a, 1), n] for j, (a, n) in cs.items()}))
    valid = [h for h in hyps if h["valid"]]
    ids = sorted(set(h["content_id"] for h in valid))
    res = dict(info=info, hyps=hyps, n_hyps=len(hyps), n_valid=len(valid), ids=ids,
               detected=len(ids) == 1, content_id=ids[0] if len(ids) == 1 else None,
               secs=time.time() - t0)
    return res


if __name__ == "__main__":
    man = json.load(open("/tmp/indep2/testset/manifest.json"))
    sel = sys.argv[1:]
    out = {}
    for a in man["audio"]:
        if sel and a["file"] not in sel:
            continue
        r = decode_audio_file("/tmp/indep2/testset/" + a["file"], a["key"])
        out[a["file"]] = r
        fam = r["info"]["families"]
        print(a["file"], "detected", r["detected"], r["content_id"], "n_hyps", r["n_hyps"], "n_valid", r["n_valid"],
              "ids", r["ids"], "top Ez", [round(f["Ez"], 1) for f in fam], "grid Ez", [round(f["Ez"], 1) for f in r["info"]["grid"]],
              "%.0fs" % r["secs"], flush=True)
        for h in r["hyps"]:
            if h["valid"]:
                print("    VALID", h["stage"], h["tau"], h["set"], h["copies"], h["content_id"], "pre %.1f rms %.2f" % (h["pre_z"], h["data_rms"]))
    json.dump(out, open("/tmp/indep2/work/audio_results_full.json" if not sel else "/tmp/indep2/work/audio_results_partial.json", "w"), indent=1)
