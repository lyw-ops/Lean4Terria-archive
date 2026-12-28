"""Starter-melee capture helpers (vanilla 1.4.5.8 through the private host; host built by tools/setup_melee_host.sh)."""
import struct
from flowlib import *
from dungeon import player_reg

def reg2sf(s, aqtype, field): s.b += bytes([81]) + bstr(aqtype + ", TerrariaServer") + bstr(field)
REGV = {"bool": (0, "<?"), "i32": (1, "<i"), "f32": (2, "<I"), "vec2": (3, "<II"), "u8": (4, "<B")}
def regval(s, tag, kind):
    """op 82: L_REG written exactly (f32 / Vector2 as raw IEEE bits)"""
    k, fmt = REGV[kind]; s.b += bytes([82, k]); s.plan.append((tag, fmt))
def regstr(s, tag): s.callm2(tag, "reg", "ToString", [], ret="str")

def frame_stub(s, w, h):
    """IngameOptions._GUIHover = Rectangle(0, 0, w, h): what the patched Item.GetDrawHitbox returns (tools/patch_drawhitbox.py)"""
    sf2reg(s, "Terraria.IngameOptions", "_GUIHover")
    regsetf(s, "X", "i32", 0); regsetf(s, "Y", "i32", 0); regsetf(s, "Width", "i32", w); regsetf(s, "Height", "i32", h)
    reg2sf(s, "Terraria.IngameOptions", "_GUIHover")

def inv_reg(s, slot): player_reg(s); regf(s, "inventory"); regidx(s, slot)
def f32(bits): return struct.unpack("<f", struct.pack("<I", bits))[0]

# ---- per-frame capture --------------------------------------------------------------------------------------------
PLAYER_F = [("position", "vec2"), ("velocity", "vec2"), ("direction", "i32"), ("controlUseItem", "bool"), ("releaseUseItem", "bool"),
            ("itemAnimation", "i32"), ("itemAnimationMax", "i32"), ("itemTime", "i32"), ("itemTimeMax", "i32"), ("toolTime", "i32"),
            ("itemRotation", "f32"), ("itemLocation", "vec2"), ("heldProj", "i32"), ("attackCD", "i32"), ("reuseDelay", "i32"),
            ("channel", "bool"), ("autoReuseAllWeapons", "bool"), ("pendingItemReuse", "bool"), ("gravDir", "f32"),
            ("immune", "bool"), ("immuneTime", "i32"), ("meleeCrit", "i32"), ("meleeSpeed", "f32"), ("meleeDamage", "f32"), ("luck", "f32"),
            ("gfxOffY", "f32"), ("fullRotation", "f32"), ("statLife", "i32")]
PLAYER_SUB = [("compositeFrontArm", "enabled", "bool"), ("compositeFrontArm", "rotation", "f32"), ("compositeFrontArm", "stretch", "i32"),
              ("bodyFrame", "Y", "i32")]
PROJ_F = [("active", "bool"), ("type", "i32"), ("owner", "i32"), ("position", "vec2"), ("velocity", "vec2"), ("width", "i32"), ("height", "i32"),
          ("timeLeft", "i32"), ("rotation", "f32"), ("scale", "f32"), ("alpha", "i32"), ("direction", "i32"), ("spriteDirection", "i32"),
          ("penetrate", "i32"), ("damage", "i32"), ("originalDamage", "i32"), ("knockBack", "f32"), ("frame", "i32"), ("extraUpdates", "i32"),
          ("numUpdates", "i32"), ("tileCollide", "bool"), ("friendly", "bool"), ("hide", "bool"), ("ownerHitCheck", "bool"),
          ("usesLocalNPCImmunity", "bool"), ("localNPCHitCooldown", "i32"), ("usesIDStaticNPCImmunity", "bool"), ("idStaticNPCHitCooldown", "i32"),
          ("aiStyle", "i32"), ("numHits", "i32"), ("melee", "bool"), ("noEnchantmentVisuals", "bool"), ("stopsDealingDamageAfterPenetrateHits", "bool")]
PROJ_ARR = [("ai", 0), ("ai", 1), ("ai", 2), ("localAI", 0), ("localAI", 1), ("localAI", 2)]

def player_fields(s, p):
    for f, k in PLAYER_F: player_reg(s); regf(s, f); regval(s, p + "pl." + f, k)
    for a, f, k in PLAYER_SUB: player_reg(s); regf(s, a); regf(s, f); regval(s, p + "pl." + a + "." + f, k)

def proj_fields(s, p, slots):
    for i in slots:
        for f, k in PROJ_F: sf2reg(s, "Terraria.Main", "projectile"); regidx(s, i); regf(s, f); regval(s, "%spr%d.%s" % (p, i, f), k)
        for f, j in PROJ_ARR:
            sf2reg(s, "Terraria.Main", "projectile"); regidx(s, i); regf(s, f); regidx(s, j); regval(s, "%spr%d.%s%d" % (p, i, f, j), "f32")

def meleebox(s, tag):
    """ItemCheck_GetMeleeHitbox(HeldItem, heldItemFrame stub) after the frame -> (dontAttack, X, Y, W, H)"""
    s.callm2("_held", "player", "get_HeldItem", [], ret="reg"); s.b += bytes([83]); s.plan.append((tag, "<?iiii"))

def unpack(kind, v):
    if kind == "f32": return "0x%08x" % v
    if kind == "vec2": return ["0x%08x" % v[0], "0x%08x" % v[1]]
    return v

class MeleeSession:
    """One vanilla frame per tick (DoUpdateInWorld_Inner order, the stages this fixture needs):
         SwapRandom("UpdatePlayers"); keys + Main.mouseX/Y (screenPosition (0,0)); Main.player[1].Update(1)    -> record 'P'
         SwapRandom("UpdateNPCs"); Main.UpdateWorld_NPCs()                                                    -> record 'N'
         SwapRandom("UpdateProjectiles"); Main.UpdateWorld_Projectiles()                                      -> record 'J'
         SwapRandom("UpdateItems"); Main.UpdateWorld_Items()
       then the per-frame draw lines (STACKACCEL, mouseInterface = false, DrawInterface_26_InterfaceLogic3, stackSplit).
       UpdateWorld_SpawnNPCs / PressurePlates / Gores / Dust / time are not run (no natural spawns; the dedicated host has no
       gores/dust).  IngameOptions._GUIHover holds the held item's texture frame for the patched GetDrawHitbox."""
    def __init__(self, inv, stand, floor, name, frame=(32, 32), pre=None, world=None, proj_slots=(0, 1, 2), npc=None):
        self.s = s = CStream()
        setup_native(s, inv, stand, floor, world)
        sets(s, "Terraria.Player+Settings", "CraftFromNearbyChests", "bool", True)
        frame_stub(s, *frame)
        if pre: pre(s)
        self.name, self.plan, self.proj_slots, self.npc = name, [], proj_slots, npc
        s.gets("autoReuseAll", "Terraria.Main", "SettingsEnabled_AutoReuseAllItems", "bool")
        s.callm2("seed", "sfield", "get_Seed", [], ret="i32", static_type="Terraria.Main", static_field="ActiveWorldFileData")
        for st in ("UpdatePlayers", "UpdateNPCs", "UpdateProjectiles"):
            s.swap(st); s.rng_state("rng0_" + st)
    def tick(self, phase, keys=(), mouse_px=None):
        s = self.s; keys = set(keys)
        s.swap("UpdatePlayers"); s.keys(keys)
        s.setf("Main", "screenPosition", "vec2", (0.0, 0.0))
        if mouse_px: s.setf("Main", "mouseX", "i32", int(mouse_px[0])); s.setf("Main", "mouseY", "i32", int(mouse_px[1]))
        s.calli("Update", WHO)
        player_fields(s, "P."); meleebox(s, "P.box"); proj_fields(s, "P.", self.proj_slots)
        if self.npc: self.npc(s, "P.")
        s.rng_state("rP")
        s.swap("UpdateNPCs"); s.callm("un", "maininst", "UpdateWorld_NPCs", [])
        if self.npc: self.npc(s, "N.")
        s.rng_state("rN")
        s.swap("UpdateProjectiles"); s.callm("uj", "maininst", "UpdateWorld_Projectiles", [])
        proj_fields(s, "J.", self.proj_slots)
        if self.npc: self.npc(s, "J.")
        s.rng_state("rJ")
        s.swap("UpdateItems"); s.callm("ui", "maininst", "UpdateWorld_Items", [])
        s.b += bytes([77]); s.setf("player", "mouseInterface", "bool", False)
        s.callm2("il3", "static", "DrawInterface_26_InterfaceLogic3", [], static_type="Terraria.Main")
        if "MouseLeft" not in keys: s.setf("Main", "stackSplit", "i32", 0)
        s.b += bytes([74])
        s.gets("end", "Terraria.Main", "stackSplit", "i32")
        self.plan.append(dict(phase=phase, keys=sorted(keys), mouse_px=list(mouse_px) if mouse_px else None))
    def run(self):
        res, _ = run_named(self.name, self.s); self.res = res
        kinds = {}
        for f, k in PLAYER_F: kinds["pl." + f] = k
        for a, f, k in PLAYER_SUB: kinds["pl.%s.%s" % (a, f)] = k
        for i in self.proj_slots:
            for f, k in PROJ_F: kinds["pr%d.%s" % (i, f)] = k
            for f, j in PROJ_ARR: kinds["pr%d.%s%d" % (i, f, j)] = "f32"
        kinds.update(NPC_KINDS)
        head, ticks, cur, rng = {}, [], None, {}
        i = 0
        while i < len(res):
            tag, v = res[i]
            if tag.endswith(".seed0"):
                st = [res[i + k][1] for k in range(56)]; name = tag[:-6]; i += 56
                if name.startswith("rng0_"): head[name] = st
                else:
                    cur["rng_" + name[1]] = st
                continue
            i += 1
            if tag in ("autoReuseAll", "seed"): head[tag] = v if tag == "autoReuseAll" else v["ret"]; continue
            if tag == "P.pl.position":
                cur = dict(self.plan[len(ticks)]); cur.update(P={}, N={}, J={}); ticks.append(cur)
            if tag[:2] in ("P.", "N.", "J."):
                stage, rest = tag[0], tag[2:]
                if rest == "box":
                    cur[stage]["meleeHitbox"] = dict(dontAttack=v[0], x=v[1], y=v[2], w=v[3], h=v[4]); continue
                cur[stage][rest] = unpack(kinds.get(rest, "i32"), v) if rest in kinds else v
        # rng draws per stage, each stream counted from its own previous state
        prev = {k: (head["rng0_" + st], 0) for k, st in (("P", "UpdatePlayers"), ("N", "UpdateNPCs"), ("J", "UpdateProjectiles"))}
        for t in ticks:
            for k in "PNJ":
                n, inext = draws_between(prev[k][1], prev[k][0], t["rng_" + k]); t[k]["rng_draws"] = n; prev[k] = (t["rng_" + k], inext)
        return head, ticks

# ---- fixture NPC -------------------------------------------------------------------------------------------------
NPC_F = [("active", "bool"), ("type", "i32"), ("netID", "i32"), ("life", "i32"), ("lifeMax", "i32"), ("defense", "i32"), ("damage", "i32"),
         ("position", "vec2"), ("velocity", "vec2"), ("width", "i32"), ("height", "i32"), ("direction", "i32"), ("spriteDirection", "i32"),
         ("knockBackResist", "f32"), ("justHit", "bool"), ("aiStyle", "i32"), ("target", "i32"), ("takenDamageMultiplier", "f32"),
         ("dontTakeDamage", "bool"), ("immortal", "bool"), ("realLife", "i32"), ("lifeRegen", "i32"), ("timeLeft", "i32"), ("value", "f32")]
NPC_ARR = [("ai", 0, "f32"), ("ai", 1, "f32"), ("ai", 2, "f32"), ("ai", 3, "f32"), ("immune", 1, "i32"), ("immune", 255, "i32"), ("playerInteraction", 1, "bool")]

def npc_reg(s, i): sf2reg(s, "Terraria.Main", "npc"); regidx(s, i)
def npc_fields(slot):
    def w(s, p):
        for f, k in NPC_F: npc_reg(s, slot); regf(s, f); regval(s, "%snpc.%s" % (p, f), k)
        for f, j, k in NPC_ARR: npc_reg(s, slot); regf(s, f); regidx(s, j); regval(s, "%snpc.%s%d" % (p, f, j), k)
        player_reg(s); regf(s, "meleeNPCHitCooldown"); regidx(s, slot); regval(s, p + "npc.meleeNPCHitCooldown", "i32")
    return w
NPC_KINDS = dict([("npc." + f, k) for f, k in NPC_F] + [("npc.%s%d" % (f, j), k) for f, j, k in NPC_ARR] + [("npc.meleeNPCHitCooldown", "i32")])

def spawn_npc(s, tag, x, y, typ, set_fields=()):
    """NPC.NewNPC(null, x, y, typ, 0, 0, 0, 0, 0, 255) then field overrides [(field, kind, value)] on that slot"""
    s.callm2(tag, "static", "NewNPC", [("null", None), ("i32", x), ("i32", y), ("i32", typ), ("i32", 0), ("f32", 0.0), ("f32", 0.0),
                                       ("f32", 0.0), ("f32", 0.0), ("i32", 255)], ret="i32", static_type="Terraria.NPC")
