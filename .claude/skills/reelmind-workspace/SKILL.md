---
name: reelmind-workspace
description: Process a user's video job in REELMIND-WORKSPACE - pull the confirmed job (video + Target Profile questionnaire) from the private workspace artifact, analyse it, report contradictions before processing, run the EXISTING REELMIND CHIP marker embedder, verify and deliver the result. Use when the user says to process a workspace job, "обработай задание", "продолжи RM-...", or asks about REELMIND-WORKSPACE.
---
# REELMIND-WORKSPACE job processing
Read `REELMIND-WORKSPACE/CLAUDE.md` and follow its job protocol exactly. Never modify `reelmind_chip/`. Analyse the video and every questionnaire answer before `ws.py process`; if answers contradict or information is missing, set decision `clarify` and stop. No claims about Instagram effects.
