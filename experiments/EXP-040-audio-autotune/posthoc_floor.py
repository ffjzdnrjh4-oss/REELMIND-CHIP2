#!/usr/bin/env python3
"""POST-HOC (not pre-registered): effect of a minimum-level floor on the autotune policy (level = max(L*+4, floor), capped at -20 dB), held-out transforms only.
Reads results.jsonl (decode rows with role 'panel' / 'heldout')."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))]
dec = [r for r in rows if r.get("kind") == "decode"]
roles = {r["role"] for r in dec}; hosts = sorted({r["host"] for r in dec}); levels = sorted({r["level"] for r in dec})
held = lambda r: r["role"] != "panel"
ok = {(r["host"], r["level"], r["transform"]): r["ok"] for r in dec}
panel_tf = sorted({r["transform"] for r in dec if r["role"] == "panel"}); held_tf = sorted({r["transform"] for r in dec if held(r)})
Lstar = {}
for h in hosts:
    for L in levels:
        if all(ok.get((h, L, t), False) for t in panel_tf): Lstar[h] = L; break
print("hosts", len(hosts), "roles", roles, "panel", panel_tf, "held-out", held_tf)
for floor in (None, -56, -52, -48, -44):
    k = n = 0; lv = []; per = {}
    for h in hosts:
        base = Lstar.get(h)
        if base is None: continue
        L = base + 4 if floor is None else max(base + 4, floor); L = min(L, -20); L = min(levels, key=lambda x: abs(x - L)); lv.append(L)
        c = sum(ok.get((h, L, t), False) for t in held_tf); k += c; n += len(held_tf); per[h] = c
    nn = sum(ok.get((h, min(levels, key=lambda x: abs(x - (Lstar[h] + 4 if floor is None else max(Lstar[h] + 4, floor)))), "noise20_aac64"), False) for h in hosts if h in Lstar)
    print(f"floor {floor}: held-out {k}/{n} = {100 * k / n:.1f}%  mean level {sum(lv) / len(lv):.1f} dB  noise20 cells {nn}/{len(lv)}")
