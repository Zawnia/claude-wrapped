"""Refresh skills/claude-wrapped/assets/prices.json from pydantic/genai-prices (MIT). For maintainers: needs PyYAML.

usage: python tools/update_prices.py [commit]   # default: the latest commit on main
The skill itself only reads the JSON written here, with the standard library, offline.
"""
import json, os, sys, urllib.request
from datetime import date

import yaml

REPO, PATH = "pydantic/genai-prices", "prices/providers/anthropic.yml"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "claude-wrapped", "assets", "prices.json")

ref = sys.argv[1] if len(sys.argv) > 1 else json.load(urllib.request.urlopen(f"https://api.github.com/repos/{REPO}/commits/main"))["sha"]
data = yaml.safe_load(urllib.request.urlopen(f"https://raw.githubusercontent.com/{REPO}/{ref}/{PATH}"))
models = []
for m in data["models"]:
    fast = next((v["prices"] for v in m.get("price_variants", []) if v.get("when") == {"speed": "fast"}), None)
    models.append({"id": m["id"], "match": m["match"], "prices": m["prices"], **({"fast": fast} if fast else {})})
out = {"source": f"https://github.com/{REPO}/blob/{ref}/{PATH}",
       "license": "MIT, Copyright (c) Pydantic Services Inc. 2025 to present",
       "updated": date.today().isoformat(), "models": models}
with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
    json.dump(out, fh, indent=1, default=str)  # default=str: YAML dates become ISO strings
    fh.write("\n")
print(f"{OUT}: {len(models)} models from {ref[:10]}")
