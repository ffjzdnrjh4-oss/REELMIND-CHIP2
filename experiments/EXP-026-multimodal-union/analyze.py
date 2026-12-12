#!/usr/bin/env python3
"""EXP-026 analysis (pre-registered in config.json)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); CFG = json.load(open(os.path.join(HERE, "config.json"))); D = CFG["design"]
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))][1:]
out = {"scenarios": {}, "tests": {}}
for sn in D["scenarios"]:
    s = [r for r in rows if r["kind"] == "scenario" and r["scenario"] == sn]; n = len(s)
    out["scenarios"][sn] = {"video": f"{sum(r['video_exact'] for r in s)}/{n}", "audio": f"{sum(r['audio_exact'] for r in s)}/{n}", "union": f"{sum(r['video_exact'] or r['audio_exact'] for r in s)}/{n}",
                            "id_disagreement": sum(1 for r in s if r["video_detected"] and r["audio_detected"] and r["audio_id"] != r["cid"] and r["video_exact"]), "audio_false_id": sum(1 for r in s if r["audio_detected"] and r["audio_id"] != r["cid"])}
g = lambda sn, ch: int(out["scenarios"][sn][ch].split("/")[0])
out["tests"]["H_M1"] = {"S2_audio": g("S2_abr360_400k_aac64", "audio"), "S2_video": g("S2_abr360_400k_aac64", "video"), "supported": bool(g("S2_abr360_400k_aac64", "audio") >= 5 and g("S2_abr360_400k_aac64", "video") <= 3)}
out["tests"]["H_M2"] = {"S4_video": g("S4_abr540_400k_audio_replaced", "video"), "S4_audio": g("S4_abr540_400k_audio_replaced", "audio"), "S4_audio_detected": sum(r["audio_detected"] for r in rows if r["kind"] == "scenario" and r["scenario"] == "S4_abr540_400k_audio_replaced"),
                     "supported": bool(g("S4_abr540_400k_audio_replaced", "video") >= 5 and sum(r["audio_detected"] for r in rows if r["kind"] == "scenario" and r["scenario"] == "S4_abr540_400k_audio_replaced") == 0)}
sc = [r for r in rows if r["kind"] == "scenario"]
out["tests"]["wrong_key"] = {"video_false": sum(r["video_wrong_detected"] for r in sc), "audio_false": sum(r["audio_wrong_detected"] for r in sc), "decodes": len(sc)}
ct = [r for r in rows if r["kind"] == "control_unmarked"]
out["tests"]["control_unmarked"] = {"decodes": len(ct), "video_false": sum(r["video_detected"] for r in ct), "audio_false": sum(r["audio_detected"] for r in ct)}
json.dump(out, open(os.path.join(HERE, "summary.json"), "w"), indent=1); print(json.dumps(out, indent=1))
