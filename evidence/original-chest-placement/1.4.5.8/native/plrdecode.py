#!/usr/bin/env python3
"""Independent read-only decoder for vanilla Terraria 1.4.5.8 .plr (version 326).
Ciphertext -> plaintext: AES-128-CBC (RijndaelManaged), key = IV = UTF-16LE("h3y_gUyZ") = 6800330079005f006700550079005a00,
written with PKCS7 padding (Player.InternalSavePlayerFile), read back with PaddingMode.None (Player.LoadPlayer).
Decryption is done by the system `openssl enc -d -aes-128-cbc -nopad`.  Field order = Player.Serialize (IL).
usage: plrdecode.py <file.plr> [--json out.json] [--plain out.bin]"""
import sys, struct, subprocess, json, datetime

KEY = "h3y_gUyZ".encode("utf-16-le").hex()
SLIDER_IDS = {14}

def decrypt(path):
    return subprocess.run(["openssl", "enc", "-d", "-aes-128-cbc", "-K", KEY, "-iv", KEY, "-nopad", "-in", path],
                          check=True, capture_output=True).stdout

class R:
    def __init__(s, d): s.d, s.p = d, 0
    def u8(s): v = s.d[s.p]; s.p += 1; return v
    def b(s): return bool(s.u8())
    def i32(s): v = struct.unpack_from("<i", s.d, s.p)[0]; s.p += 4; return v
    def u32(s): v = struct.unpack_from("<I", s.d, s.p)[0]; s.p += 4; return v
    def i64(s): v = struct.unpack_from("<q", s.d, s.p)[0]; s.p += 8; return v
    def u64(s): v = struct.unpack_from("<Q", s.d, s.p)[0]; s.p += 8; return v
    def u16(s): v = struct.unpack_from("<H", s.d, s.p)[0]; s.p += 2; return v
    def f32(s): v = struct.unpack_from("<f", s.d, s.p)[0]; s.p += 4; return v
    def s(s):
        n = 0; sh = 0
        while True:
            c = s.u8(); n |= (c & 0x7F) << sh; sh += 7
            if not c & 0x80: break
        v = s.d[s.p:s.p + n].decode("utf-8"); s.p += n; return v

def dt(v):
    ticks = v & 0x3FFFFFFFFFFFFFFF
    try: return (datetime.datetime(1, 1, 1) + datetime.timedelta(microseconds=ticks // 10)).isoformat()
    except Exception: return None

def item(r, fav=True, stack=True):
    it = {"type": r.i32()}
    if stack: it["stack"] = r.i32()
    it["prefix"] = r.u8()
    if fav: it["favorited"] = r.b()
    return it

def parse(d, lens=None):
    L = dict(armor=20, dye=10, inventory=58, misc=5, bank=40, buffs=44, spawn=200, hideInfo=13, dpad=4, builderAcc=12, loadouts=3, hideVisibleAccessory=10)
    if lens: L.update(lens)
    r = R(d); o = {}; off = {}
    o["version"] = r.i32(); m = r.u64(); o["magic"] = (m & 0xFFFFFFFFFFFFFF).to_bytes(7, "little").decode(); o["fileType"] = m >> 56
    o["revision"] = r.u32(); o["favoriteFlags"] = r.u64()
    off["name"] = r.p; o["name"] = r.s(); o["difficulty"] = r.u8(); o["playTimeTicks"] = r.i64()
    o["hair"] = r.i32(); o["hairDye"] = r.u8(); o["team"] = r.u8()
    o["hideVisibleAccessoryBits"] = [r.u8(), r.u8()]; o["hideMisc"] = r.u8(); o["skinVariant"] = r.u8()
    off["statLife"] = r.p
    o["statLife"], o["statLifeMax"], o["statMana"], o["statManaMax"] = r.i32(), r.i32(), r.i32(), r.i32()
    for k in ("extraAccessory", "unlockedBiomeTorches", "UsingBiomeTorches", "ateArtisanBread", "alwaysFalse", "usedAegisCrystal", "usedAegisFruit",
              "usedArcaneCrystal", "usedGalaxyPearl", "usedGummyWorm", "usedAmbrosia", "downedDD2EventAnyDifficulty"):
        o[k] = r.b()
    o["taxMoney"], o["numberOfDeathsPVE"], o["numberOfDeathsPVP"] = r.i32(), r.i32(), r.i32()
    o["colors"] = {k: [r.u8(), r.u8(), r.u8()] for k in ("hair", "skin", "eye", "shirt", "underShirt", "pants", "shoe")}
    off["armor"] = r.p; o["armor"] = [item(r, stack=False) for _ in range(L["armor"])]
    off["dye"] = r.p; o["dye"] = [item(r, stack=False) for _ in range(L["dye"])]
    off["inventory"] = r.p; o["inventory"] = [item(r) for _ in range(L["inventory"])]
    off["misc"] = r.p; o["misc"] = [dict(equip=item(r, False, False), dye=item(r, False, False)) for _ in range(L["misc"])]
    off["banks"] = r.p
    for bk in ("bank", "bank2", "bank3"): o[bk] = [item(r, fav=False) for _ in range(L["bank"])]
    o["bank4"] = [item(r) for _ in range(L["bank"])]
    o["voidVaultInfo"] = r.u8()
    off["buffs"] = r.p; o["buffs"] = [(r.i32(), r.i32()) for _ in range(L["buffs"])]
    off["spawnPoints"] = r.p; sp = []
    for _ in range(L["spawn"]):
        x = r.i32()
        if x == -1: break
        sp.append(dict(x=x, y=r.i32(), worldId=r.i32(), worldName=r.s()))
    o["spawnPoints"] = sp
    o["hbLocked"] = r.b(); o["hideInfo"] = [r.b() for _ in range(L["hideInfo"])]
    o["anglerQuestsFinished"] = r.i32(); o["dpadBindings"] = [r.i32() for _ in range(L["dpad"])]
    o["builderAccStatus"] = [r.i32() for _ in range(L["builderAcc"])]; o["bartenderQuestLog"] = r.i32()
    off["dead"] = r.p; o["dead"] = r.b()
    if o["dead"]: o["respawnTimer"] = r.i32()
    raw = r.i64(); o["lastTimePlayerWasSaved"] = dict(raw=raw, utc=dt(raw)); o["golferScoreAccumulated"] = r.i32()
    off["creativeSacrifices"] = r.p
    o["creativeSacrificesFlag"] = r.b(); n = r.i32(); o["creativeSacrifices"] = [(r.s(), r.i32()) for _ in range(n)]
    off["temporarySlots"] = r.p; bits = r.u8(); o["temporarySlotBits"] = bits
    o["temporarySlots"] = {nm: item(r, fav=False) for i, nm in enumerate(("mouseItem", "creativeMenuItem", "guideItem", "reforgeItem")) if bits & (1 << i)}
    off["creativePowers"] = r.p; pw = []
    while r.b():
        pid = r.u16()
        # IPersistentPerPlayerContent.Save payloads in 1.4.5.8: GodmodePower / FarPlacementRangePower write a bool,
        # SpawnRateSliderPerPlayerPower writes its float slider (observed ids 5, 11 -> bool; 14 -> float)
        if pid in SLIDER_IDS: pw.append(dict(id=pid, float=r.f32()))
        else: pw.append(dict(id=pid, bool=r.b()))
    o["creativePowersPerPlayer"] = pw
    o["superCartBits"] = r.u8(); o["CurrentLoadoutIndex"] = r.i32()
    off["loadouts"] = r.p
    o["loadouts"] = [dict(armor=[item(r) for _ in range(L["armor"])], dye=[item(r) for _ in range(L["dye"])],
                          hide=[r.b() for _ in range(L["hideVisibleAccessory"])]) for _ in range(L["loadouts"])]
    o["voiceVariant"] = r.u8(); o["voicePitchOffset"] = r.f32()
    n = r.i32(); o["craftingRefunds"] = [item(r, fav=False) for _ in range(n)]
    n = r.i32(); o["oneTimeDialoguesSeen"] = [r.s() for _ in range(n)]
    o["plaintext_used"] = r.p; o["plaintext_len"] = len(d)
    pad = d[r.p:]; o["padding"] = dict(length=len(pad), pkcs7=len(pad) > 0 and all(x == len(pad) for x in pad))
    o["offsets"] = off
    return o

if __name__ == "__main__":
    path = sys.argv[1]; d = decrypt(path)
    o = parse(d)
    if "--plain" in sys.argv: open(sys.argv[sys.argv.index("--plain") + 1], "wb").write(d)
    if "--json" in sys.argv: json.dump(o, open(sys.argv[sys.argv.index("--json") + 1], "w"), indent=1)
    inv = [(i, x["type"], x["stack"], x["prefix"]) for i, x in enumerate(o["inventory"]) if x["type"]]
    print("file %s: version %d magic %s type %d revision %d | name %r difficulty %d life %d/%d mana %d/%d dead %s | spawn %s"
          % (path, o["version"], o["magic"], o["fileType"], o["revision"], o["name"], o["difficulty"], o["statLife"], o["statLifeMax"],
             o["statMana"], o["statManaMax"], o["dead"], o["spawnPoints"]))
    print("inventory (slot,type,stack,prefix):", inv)
    print("appearance: hair %d skinVariant %d colors %s voice %d/%.2f" % (o["hair"], o["skinVariant"], o["colors"], o["voiceVariant"], o["voicePitchOffset"]))
    print("lastSaved %s playTime ticks %d | plaintext %d/%d bytes used, padding %s | powers %s"
          % (o["lastTimePlayerWasSaved"]["utc"], o["playTimeTicks"], o["plaintext_used"], o["plaintext_len"], o["padding"], o["creativePowersPerPlayer"]))
