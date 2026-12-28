#!/usr/bin/env python3
"""Copy the managed libraries that TerrariaServer.exe carries as manifest resources
(ReLogic, Newtonsoft.Json, ...) into a directory, so a host process can resolve them
by plain probing instead of the game's AssemblyResolve hook.  Read-only on the input.
usage: extract_embedded.py <TerrariaServer.exe> <out-dir>"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clr_meta import Meta
m = Meta(sys.argv[1])
for name, off, impl in m.resources():
    if name.lower().endswith(".dll") and impl == 0:
        data = bytes(m.resource_bytes(name))
        assert data[:2] == b"MZ", name
        # resource "Terraria.Libraries.<Dir>.<File>.dll" -> the assembly's own file name
        parts = name.split(".")
        short = {"ReLogic.dll": "ReLogic.dll", "CF.dll": "Ionic.Zip.CF.dll", "Json.dll": "Newtonsoft.Json.dll",
                 "CsvHelper.dll": "CsvHelper.dll", "NET.dll": "Steamworks.NET.dll", "Net.dll": "RailSDK.Net.dll"}
        out = short[".".join(parts[-2:])]
        with open(os.path.join(sys.argv[2], out), "wb") as f:
            f.write(data)
        print("%-55s -> %s (%d bytes)" % (name, out, len(data)))
