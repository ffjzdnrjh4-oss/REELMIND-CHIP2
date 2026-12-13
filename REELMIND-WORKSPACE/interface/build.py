#!/usr/bin/env python3
"""Build interface/dist/index.html from index.tpl.html + config/profile_options.json (the single source of questionnaire options,
shared with the validator in wslib.py). Output is what gets published as the private Claude artifact."""
import json, os
here = os.path.dirname(os.path.abspath(__file__))
opts = open(os.path.join(here, "..", "config", "profile_options.json"), encoding="utf-8").read()
opts = json.dumps(json.loads(opts), ensure_ascii=False).replace("<", "\\u003c")
tpl = open(os.path.join(here, "index.tpl.html"), encoding="utf-8").read()
assert tpl.count("/*OPTIONS_JSON*/null") == 1
os.makedirs(os.path.join(here, "dist"), exist_ok=True)
with open(os.path.join(here, "dist", "index.html"), "w", encoding="utf-8") as f:
    f.write(tpl.replace("/*OPTIONS_JSON*/null", opts))
print("built dist/index.html", os.path.getsize(os.path.join(here, "dist", "index.html")), "bytes")
