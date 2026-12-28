#!/usr/bin/env python3
"""Private host copy of TerrariaServer.exe with four small changes, so that the dedicated-server assembly runs the
desktop client's held-item / melee-hitbox path in the starter-melee captures.  Everything else is byte-identical.

1. Item.GetDrawHitbox(int type, Player user):
       IL_0000 ldsfld Main::dedServ ; IL_0005 brfalse.s IL_000d ; IL_0007 call Rectangle::get_Empty() ; IL_000c ret
   The client returns TextureAssets.Item[type].Frame(...): for the Copper Shortsword (3507) and the Wooden Sword (24)
   that is the whole 32x32 texture (Item_3507.xnb / Item_24.xnb, tools/xnb_size.py; neither is animated nor IsFood).
   IL_0007 `call Rectangle::get_Empty()` -> `ldsfld IngameOptions::_GUIHover` (a static Rectangle used only by the
   in-game options menu drawing); the capture sets it to the held item's frame (op 81 REG2SF), so the dedicated branch
   returns the client's frame.
2. Player.ItemCheck_ApplyUseStyle(float mountOffset, Item sItem, Rectangle heldItemFrame):
       IL_0000 ldsfld Main::dedServ ; IL_0005 brfalse.s IL_0008 ; IL_0007 ret
   (the server never computes itemLocation / itemRotation) -> IL_0000 `ldc.i4.0` + 4 x `nop`.
3. Player.ItemCheck_GetMeleeHitbox(Item, Rectangle heldItemFrame, ref bool dontAttack, ref Rectangle itemRectangle):
       IL_002b ldsfld Main::dedServ ; IL_0030 brtrue IL_00ba     (server: keep the 32x32 placeholder box)
   -> IL_002b `ldc.i4.0` + 4 x `nop` (client: heldItemFrame size; for 3507 / 24 also 32x32).
4. CombatText.NewText(Rectangle, Color, string, bool dramatic, bool dot):
       IL_002a ldsfld FontAssets::CombatText ; ldloc.1 ; ldelem.ref ; callvirt Asset.get_Value ; ldarg.2 ;
       callvirt DynamicSpriteFont::MeasureString(string) ; IL_003c stloc.2
   The dedicated host has no font assets (NullReferenceException on every hit).  The 18 bytes become
   `call Vector2::get_Zero()` + 13 x `nop`: the text size only places the floating number on screen; the three Main.rand
   draws of NewText (position jitter and velocity) stay as on the client.
usage: patch_drawhitbox.py <in TerrariaServer.exe> <out TerrariaServer.exe>"""
import sys, os, struct, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cil_probe import Assembly, find_method
src, dst = sys.argv[1:3]
a = Assembly(src); d = bytearray(a.d)
GUIHOVER = 0x040001C2
assert a.field_name(GUIHOVER & 0xFFFFFF) == "Terraria.IngameOptions::_GUIHover"

def code_of(tname, mname):
    hits = find_method(a, tname, mname); assert len(hits) == 1, hits
    p = a.off(hits[0][3]); assert a.d[p] & 3 == 3, "fat header expected"
    return p + 12

def dedserv_at(code, il):
    tok = struct.unpack_from("<I", a.d, code + il + 1)[0]
    assert a.d[code + il] == 0x7E and a.field_name(tok & 0xFFFFFF) == "Terraria.Main::dedServ", (hex(il), a.d[code + il:code + il + 5].hex())
    d[code + il:code + il + 5] = bytes([0x16, 0, 0, 0, 0])
    return "%s ldsfld dedServ -> ldc.i4.0" % hex(code + il)

log = []
c = code_of("Terraria.Item", "GetDrawHitbox")
b = a.d[c:c + 13]
assert b[0] == 0x7E and b[5:7] == bytes([0x2C, 0x06]) and b[7] == 0x28 and b[12] == 0x2A, b.hex()
assert "get_Empty" in str(a.token(struct.unpack_from("<I", b, 8)[0]))
d[c + 7:c + 12] = bytes([0x7E]) + struct.pack("<I", GUIHOVER)
log.append("GetDrawHitbox %s call get_Empty -> ldsfld _GUIHover" % hex(c + 7))
c = code_of("Terraria.Player", "ItemCheck_ApplyUseStyle")
assert a.d[c + 5:c + 8] == bytes([0x2C, 0x01, 0x2A]); log.append("ItemCheck_ApplyUseStyle " + dedserv_at(c, 0))
c = code_of("Terraria.Player", "ItemCheck_GetMeleeHitbox")
assert a.d[c + 0x30] == 0x3A; log.append("ItemCheck_GetMeleeHitbox " + dedserv_at(c, 0x2B))

hits = [h for h in find_method(a, "Terraria.CombatText", "NewText")]
for h in hits:
    p = a.off(h[3])
    if a.d[p] & 3 != 3: continue
    c = p + 12
    if a.d[c + 0x2a] == 0x7E and "FontAssets::CombatText" in a.field_name(struct.unpack_from("<I", a.d, c + 0x2b)[0] & 0xFFFFFF): break
else: raise SystemExit("CombatText.NewText(string) not found")
assert a.d[c + 0x2f] == 0x07 and a.d[c + 0x30] == 0x9A and a.d[c + 0x31] == 0x6F and a.d[c + 0x36] == 0x04 and a.d[c + 0x37] == 0x6F and a.d[c + 0x3c] == 0x0C
assert "MeasureString" in str(a.token(struct.unpack_from("<I", a.d, c + 0x38)[0]))
# a MemberRef to Vector2::get_Zero() that the assembly already uses (Projectile.Update IL_1544)
pu = a.off(find_method(a, "Terraria.Projectile", "Update")[0][3]) + 12
zero = struct.unpack_from("<I", a.d, pu + 0x1545)[0]
assert a.d[pu + 0x1544] == 0x28 and "Vector2::get_Zero" in str(a.token(zero)), a.token(zero)
d[c + 0x2a:c + 0x3c] = bytes([0x28]) + struct.pack("<I", zero) + bytes(13)
log.append("CombatText.NewText %s MeasureString -> Vector2.Zero" % hex(c + 0x2a))
open(dst, "wb").write(d)
print("\n".join(log)); print("sha256 in %s out %s" % (hashlib.sha256(a.d).hexdigest(), hashlib.sha256(d).hexdigest()))
