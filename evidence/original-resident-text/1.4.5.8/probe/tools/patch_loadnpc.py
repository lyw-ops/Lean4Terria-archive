#!/usr/bin/env python3
"""Private host copy of TerrariaServer.exe: Main.LoadNPC(int) returns at once.

Main.HoverOverNPCs calls Main.LoadNPC(npc.type) first for every active NPC. LoadNPC only requests the NPC texture:
    IL_0000 ldsfld TextureAssets::Npc ; ldarg.1 ; ldelem.ref ; callvirt Asset.get_State ; brtrue.s IL_0026 ;
    ldsfld Main::Assets ; ... callvirt AssetRepository.Request<Texture2D>(name, mode) ; pop ; IL_0026 ret
The dedicated host has no texture assets (NullReferenceException), so the 39 code bytes become 38 x `nop` + `ret`
(Mono compiles the whole body, so nothing invalid may follow the `ret`).
Nothing else of the assembly changes. Guards (tools/private_binary.py): the Steam install must hash to vanilla, the
target must not be a symlink and must resolve inside this probe, and an unpatched target must be the vanilla file.
usage: patch_loadnpc.py <TerrariaServer.exe to patch in place>"""
import sys, os, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cil_probe import Assembly, find_method
from private_binary import guard, steam_check, STEAM, sha
path = sys.argv[1]
steam_check()                       # the installed game is still vanilla
guard(path)                         # not a symlink, resolved inside this probe
a = Assembly(path); d = bytearray(a.d)
src_ok = hashlib.sha256(bytes(a.d)).hexdigest()
hits = find_method(a, "Terraria.Main", "LoadNPC"); assert len(hits) == 1, hits
p = a.off(hits[0][3]); hdr = a.d[p]
assert hdr & 3 == 2, "tiny header expected"
size = hdr >> 2; code = p + 1
orig = bytes(a.d[code:code + size])
if orig == bytes(size - 1) + b"\x2a":
    print("already patched"); sys.exit(0)
assert src_ok == STEAM["TerrariaServer.exe"], "the private copy to patch is not the vanilla TerrariaServer.exe: " + src_ok
assert size == 0x27 and orig[0] == 0x7E and orig[-1] == 0x2A, orig.hex()
assert "TextureAssets::Npc" in a.field_name(int.from_bytes(orig[1:5], "little") & 0xFFFFFF), orig.hex()
d[code:code + size] = bytes(size - 1) + b"\x2a"
open(path, "wb").write(d)
print("Main.LoadNPC code at file offset %s (%d bytes) -> nop x %d + ret; sha256 %s" % (hex(code), size, size - 1, hashlib.sha256(d).hexdigest()))
