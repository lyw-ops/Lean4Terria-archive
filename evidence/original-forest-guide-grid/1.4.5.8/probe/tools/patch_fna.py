#!/usr/bin/env python3
"""Private host copy of FNA.dll for headless UIElement drawing (guide-grid round).

UIElement.Draw ends / restarts the SpriteBatch around overflow-hidden children and sets the scissor rectangle; on a
host without a GPU device both reach FNA3D. Two call sites become `nop`, nothing else changes:
  * SpriteBatch.End: `ldarg.0 ; call SpriteBatch::FlushBatch()` (IL_0023, 6 bytes): End only clears beginCalled and
    customEffect, so the queued sprites stay in spriteInfos in draw order across End / Begin (Begin with a deferred
    sort mode reaches no native code and does not reset numSprites);
  * SpriteBatch.PushSprite: `ldarg.0 ; ldfld sortMode ; brtrue.s IL_013b` (IL_00de, 8 bytes) becomes `br.s IL_013b` +
    6 x nop: a Deferred batch (UIElement restarts the batch Deferred) queues the sprite's draw parameters in
    spriteInfos like the other sorted modes instead of generating vertex data (no flush ever happens);
  * GraphicsDevice.set_ScissorRectangle: `ldarg.0 ; ldfld GLDevice ; ldarga.s 1 ; call FNA3D_SetScissorRect` (IL_0007,
    13 bytes): the setter only stores INTERNAL_scissorRectangle.
Guards (tools/private_binary.py): the Steam install must hash to vanilla (and its FNA.dll to FNA_VANILLA), the target
must not be a symlink and must resolve inside this probe; an unpatched target must be the vanilla FNA.dll.
usage: patch_fna.py <FNA.dll to patch in place>"""
import sys, os, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cil_probe import Assembly, find_method
from private_binary import guard, steam_check, sha, APP
FNA_VANILLA = "46d201f59ce6c3827414b2c2c5141c218acabda605b02e564d73ca2efb2a3171"
path = sys.argv[1]
steam_check()
assert sha(os.path.join(APP, "Contents", "Resources", "FNA.dll")) == FNA_VANILLA, "Steam FNA.dll changed"
guard(path)
a = Assembly(path); d = bytearray(a.d)
src = hashlib.sha256(bytes(a.d)).hexdigest()

def code_range(tname, mname):
    hits = find_method(a, tname, mname); assert len(hits) == 1, hits
    p = a.off(hits[0][3]); hdr = a.d[p]
    if hdr & 3 == 2: return p + 1, hdr >> 2
    assert hdr & 3 == 3, hex(hdr)
    return p + 4 * (int.from_bytes(a.d[p:p + 2], "little") >> 12), int.from_bytes(a.d[p + 4:p + 8], "little")

SITES = [("Microsoft.Xna.Framework.Graphics.SpriteBatch", "End", 0x23, "02" + "28", 6, "FlushBatch", None),
         ("Microsoft.Xna.Framework.Graphics.SpriteBatch", "PushSprite", 0xde, "02" + "7b", 8, "sortMode", bytes([0x2B, 0x5B]) + bytes(6)),
         ("Microsoft.Xna.Framework.Graphics.GraphicsDevice", "set_ScissorRectangle", 0x07, "02" + "7b", 13, "GLDevice", None)]
done = 0
for t, m, off, head, n, what, repl in SITES:
    repl = repl or bytes(n)
    code, size = code_range(t, m)
    cur = bytes(d[code + off:code + off + n])
    if cur == repl: done += 1; continue
    assert src == FNA_VANILLA, "the private copy to patch is not the vanilla FNA.dll: " + src
    assert cur.hex().startswith(head), (m, cur.hex())
    tok = int.from_bytes(cur[2:6], "little")
    name = a.token(tok) if m == "End" else a.field_name(tok & 0xFFFFFF)
    assert what in name, (m, name)
    if m == "PushSprite": assert cur[6:8] == bytes([0x2D, 0x55]), cur.hex()      # brtrue.s IL_013b (from IL_00e6)
    d[code + off:code + off + n] = repl
    print("%s::%s IL_%04x: %d bytes -> %s (%s)" % (t, m, off, n, repl.hex(), name))
if done == len(SITES): print("already patched"); sys.exit(0)
open(path, "wb").write(d)
print("sha256", hashlib.sha256(d).hexdigest())
