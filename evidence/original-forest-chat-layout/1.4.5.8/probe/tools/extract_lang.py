#!/usr/bin/env python3
"""Copy the en-US localization json that Terraria.exe carries as manifest resources
(Terraria.Localization.Content.en-US*.json) into a directory, for guide_tolean.py's text -> key mapping.
Read-only on the input. usage: extract_lang.py <Terraria.exe> <out-dir>"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clr_meta import Meta
m = Meta(sys.argv[1])
os.makedirs(sys.argv[2], exist_ok=True)
for name, off, impl in m.resources():
    if name.startswith("Terraria.Localization.Content.en-US") and name.endswith(".json") and impl == 0:
        data = bytes(m.resource_bytes(name))
        with open(os.path.join(sys.argv[2], name), "wb") as f: f.write(data)
        print("%s (%d bytes)" % (name, len(data)))
