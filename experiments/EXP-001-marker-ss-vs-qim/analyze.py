#!/usr/bin/env python3
"""EXP-001 analysis. usage: python3 analyze.py dev | test.  Implements the statistics pre-registered in config.json."""
import json, math, os, sys
from collections import defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, "config.json")))


def load(phase):
    rows = [json.loads(l) for l in open(os.path.join(HERE, f"results-{phase}.jsonl"))]
    return rows[0], rows[1:]


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 2
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def boot_ci(x, n=2000, seed=7):
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    m = [rng.choice(x, len(x)).mean() for _ in range(n)]
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def dev():
    env, rows = load("dev")
    q, m = defaultdict(list), defaultdict(lambda: defaultdict(list))
    for r in rows:
        k = (r["method"], r["strength"])
        if r["kind"] == "quality":
            q[k].append(r["embed_psnr_y"])
        elif r["kind"] == "marked":
            m[k][r["transform"]].append(r)
    out, choice = [], {}
    for method in CFG["methods"]:
        best = None
        for st in CFG["methods"][method]["dev_grid_strength"]:
            k = (method, float(st)); k = k if k in q else (method, st)
            psnr = float(np.mean(q[k]))
            line = {"method": method, "strength": st, "embed_psnr_y": round(psnr, 2)}
            for tn in CFG["dev"]["transforms"]:
                rr = m[k][tn]
                line[tn] = {"exact": f"{sum(x['exact'] for x in rr)}/{len(rr)}", "mean_ber": round(float(np.mean([x['ber'] for x in rr])), 4)}
            out.append(line)
            n33 = m[k]["x264_crf33"]
            rate = sum(x["exact"] for x in n33) / max(1, len(n33))
            if psnr >= CFG["psnr_floor_db"] and (best is None or (rate, psnr) > (best[0], best[1])):
                best = (rate, psnr, st)
        choice[method] = best[2] if best else None
    json.dump({"grid": out, "selected": choice, "rule": CFG["selection_rule"]}, open(os.path.join(HERE, "dev-selection.json"), "w"), indent=1)
    for l in out:
        print(l)
    print("SELECTED:", choice)


def test():
    env, rows = load("test")
    ops = {m: s for m, s in env["ops"]}
    tl = CFG["test"]["transforms"]
    cells = defaultdict(list)
    for r in rows:
        if r["kind"] in ("marked", "sham_wrong_key", "control_unmarked"):
            cells[(r["kind"], r["method"], r["transform"])].append(r)
    qual = defaultdict(list)
    for r in rows:
        if r["kind"] == "quality":
            qual[r["method"]].append(r)
    summary = {"env": env, "quality": {}, "marked": {}, "controls": {}}
    for meth, qq in qual.items():
        summary["quality"][meth] = {k: round(float(np.mean([x[k] for x in qq])), 4) for k in ("embed_psnr_y", "psnr_y_export", "ssim_y_export", "size_ratio", "t_embed")}
        summary["quality"][meth]["n"] = len(qq)
        summary["quality"][meth]["min_embed_psnr_y"] = round(float(min(x["embed_psnr_y"] for x in qq)), 2)
    for meth in ops:
        for tn in tl:
            rr = cells[("marked", meth, tn)]
            k = sum(x["exact"] for x in rr); n = len(rr)
            lo, hi = wilson(k, n)
            blo, bhi = boot_ci([x["ber"] for x in rr])
            summary["marked"][f"{meth}|{tn}"] = {"n": n, "exact": k, "exact_rate": round(k / n, 3), "wilson95": [round(lo, 3), round(hi, 3)],
                                                 "mean_ber": round(float(np.mean([x["ber"] for x in rr])), 4), "ber_boot95": [round(blo, 4), round(bhi, 4)],
                                                 "mean_abs_z": round(float(np.mean([x["mean_abs_z"] for x in rr])), 2)}
    # controls: false-positive = valid CRC & version
    for kind in ("control_unmarked", "sham_wrong_key"):
        for meth in ops:
            rr = [x for tn in tl for x in cells[(kind, meth, tn)]]
            fp = sum(x["detected"] for x in rr)
            lo, hi = wilson(fp, len(rr))
            summary["controls"][f"{kind}|{meth}"] = {"decodes": len(rr), "false_detections": fp, "wilson95_upper": round(hi, 4)}
    # paired method contrast on BER per transform
    contrast = {}
    if len(ops) == 2:
        ma, mb = list(ops)
        for tn in tl:
            A = {(x["segment"], x["trial"]): x["ber"] for x in cells[("marked", ma, tn)]}
            B = {(x["segment"], x["trial"]): x["ber"] for x in cells[("marked", mb, tn)]}
            d = [A[k] - B[k] for k in A if k in B]
            lo, hi = boot_ci(d)
            contrast[tn] = {"diff_ber(%s-%s)" % (ma, mb): round(float(np.mean(d)), 4), "boot95": [round(lo, 4), round(hi, 4)], "pairs": len(d)}
    summary["paired_ber_contrast"] = contrast
    json.dump(summary, open(os.path.join(HERE, "summary-test.json"), "w"), indent=1)
    # markdown table
    L = ["| transform | " + " | ".join(f"{m} exact (Wilson95) / BER" for m in ops) + " |", "|---|" + "---|" * len(ops)]
    for tn in tl:
        cs = []
        for m in ops:
            c = summary["marked"][f"{m}|{tn}"]
            cs.append(f"{c['exact']}/{c['n']} ({c['wilson95'][0]:.2f}-{c['wilson95'][1]:.2f}) / {c['mean_ber']:.3f}")
        L.append(f"| {tn} | " + " | ".join(cs) + " |")
    open(os.path.join(HERE, "results-table.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    print(json.dumps(summary["quality"], indent=1)); print(json.dumps(summary["controls"], indent=1))
    # SVG chart: exact-recovery rate per transform per method
    cols = {"ss": "#2f7bff", "qim": "#ffc24d"}
    Wd, Hd, pad = 900, 360, 50
    bw = (Wd - 2 * pad) / len(tl)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {Wd} {Hd}" font-family="monospace" font-size="11"><rect width="100%" height="100%" fill="#05070d"/>']
    svg.append(f'<text x="{pad}" y="20" fill="#cfe3ff">EXP-001 exact recovery by transform (bars) with Wilson 95% interval; n per bar in labels</text>')
    for gi, tn in enumerate(tl):
        for mi, m in enumerate(ops):
            c = summary["marked"][f"{m}|{tn}"]
            x = pad + gi * bw + mi * (bw / 2.4) + 4
            w = bw / 2.4 - 4
            y0 = Hd - 70
            h = (y0 - 40) * c["exact_rate"]
            svg.append(f'<rect x="{x:.1f}" y="{y0 - h:.1f}" width="{w:.1f}" height="{h:.1f}" fill="{cols.get(m, "#999")}"/>')
            lo, hi = c["wilson95"]
            xm = x + w / 2
            svg.append(f'<line x1="{xm:.1f}" x2="{xm:.1f}" y1="{y0 - (y0 - 40) * hi:.1f}" y2="{y0 - (y0 - 40) * lo:.1f}" stroke="#fff"/>')
            svg.append(f'<text x="{xm:.1f}" y="{y0 + 12 + 11 * mi}" fill="{cols.get(m, "#999")}" text-anchor="middle">{c["exact"]}/{c["n"]}</text>')
        svg.append(f'<text x="{pad + gi * bw + bw / 2:.1f}" y="{Hd - 25}" fill="#8d99ad" text-anchor="middle" transform="rotate(-18 {pad + gi * bw + bw / 2:.1f} {Hd - 25})">{tn}</text>')
    for i, m in enumerate(ops):
        svg.append(f'<rect x="{Wd - 170}" y="{12 + 16 * i}" width="10" height="10" fill="{cols.get(m)}"/><text x="{Wd - 154}" y="{21 + 16 * i}" fill="#cfe3ff">{m} (strength {ops[m]})</text>')
    svg.append("</svg>")
    open(os.path.join(HERE, "exact-recovery.svg"), "w").write("\n".join(svg))


if __name__ == "__main__":
    {"dev": dev, "test": test}[sys.argv[1]]()
