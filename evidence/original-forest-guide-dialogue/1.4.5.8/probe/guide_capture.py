#!/usr/bin/env python3
"""Ordinary daytime Guide interaction, vanilla 1.4.5.8, through the private Mono host (TerrariaServer.exe, whose
dialogue IL is byte-identical to the desktop Terraria.exe apart from generic method-spec token numbers).

usage: guide_capture.py NAME

Fixture: the complete seed-42 small world as in the forest-spawn / critter workspaces (Guide in slot 1, Old Man in
slot 0), player 1 spawned (myPlayer = 1), no update frames run. Every probe calls the real methods:

  hover   Main.instance.HoverOverNPCs(mouseRect) with Main.mouseRight = Main.npcChatRelease = true, talkNPC reset to -1
          and Main.rand = new UnifiedRandom(seed) first. mouseRect is the 1 x 1 world rectangle Main.DrawMouseOver
          builds; it is made as the Hitbox of the inactive spare slot Main.npc[199] placed at the mouse point. The
          Guide's draw frame (frame.Width / frame.Height) is set to the desktop texture frame 40 x 56 (NPC_22.xnb
          40 x 1456, npcFrameCount 26): the dedicated server never sizes it. Main.mouseText = true skips only the
          hover tooltip (MouseTextHackZoom needs the client fonts).
  help    Main.HelpText() repeatedly (what GuideTip.Interact runs between its sound and the portrait hop).
  close   talk started, then the real Player.Update(1) in the UpdatePlayers stream while the player is moved one
          pixel per update away from the Guide until talkNPC drops to -1.
Recorded per probe: the inputs, player.talkNPC, Main.npcChatText, Main.npcChatRelease, Main.HoveringOverAnNPC,
currentNPCShowingChatBubble, Main.helpText, and the Main.rand table before / after."""
import sys
from fullworld import *
import plrlib  # noqa: F401  (registers the "reg" argument / return kinds of CALLM)
from slimelib import npc_reg

GUIDE = 1
SPARE = 199
FRAME_W, FRAME_H = 40, 56

def vec_set(s, field, v):
    s.b += bytes([78]) + bstr(field) + bytes([3]) + struct.pack("<ff", *v)

def mouse_rect(s, x, y):
    npc_reg(s, SPARE); regsetf(s, "active", "bool", False)
    npc_reg(s, SPARE); vec_set(s, "position", (float(x), float(y)))
    npc_reg(s, SPARE); regsetf(s, "width", "i32", 1)
    npc_reg(s, SPARE); regsetf(s, "height", "i32", 1)
    npc_reg(s, SPARE); s.callm2("rect", "reg", "get_Hitbox", [], ret="reg")

def state(s, p):
    player_reg(s); s.callm2(p + "talkNPC", "reg", "get_talkNPC", [], ret="i32")
    sf2reg(s, "Terraria.Main", "npcChatText"); regstr(s, p + "text")
    for f, k in (("npcChatRelease", "bool"), ("HoveringOverAnNPC", "bool"), ("helpText", "i32"), ("npcChatCornerItem", "i32")):
        s.gets(p + f, "Terraria.Main", f, k)
    sf2reg(s, "Terraria.Main", "instance"); regf(s, "currentNPCShowingChatBubble"); regval(s, p + "bubble", "i32")
    player_reg(s); regf(s, "noThrow"); regval(s, p + "noThrow", "i32")
    rng_capture(s, p + "rng.")

def guide(s, p):
    for f, k in (("position", "vec2"), ("width", "i32"), ("height", "i32"), ("active", "bool"), ("type", "i32"), ("netOffset", "vec2")):
        npc_reg(s, GUIDE); regf(s, f); regval(s, p + f, k)
    for sub in ("Width", "Height"):
        npc_reg(s, GUIDE); regf(s, "frame"); regf(s, sub); regval(s, p + "frame." + sub, "i32")

def place_player(s, x, y):
    s.setf("player", "position", "vec2", (float(x), float(y)))
    s.setf("player", "velocity", "vec2", (0.0, 0.0))

def hover(s, tag, px, py, mx, my, seed):
    place_player(s, px, py)
    player_reg(s); s.callm2("t", "reg", "SetTalkNPC", [("i32", -1)])
    s.setstr("Main", "npcChatText", "")
    for f in ("mouseRight", "npcChatRelease", "mouseText"): s.setf("Main", f, "bool", True)
    s.setf("Main", "HoveringOverAnNPC", "bool", False)
    s.b += bytes([57]) + struct.pack("<i", seed)                      # SEEDRAND: Main.rand = new UnifiedRandom(seed)
    rng_capture(s, tag + ".rng0.")
    mouse_rect(s, mx, my)
    s.callm2(tag + ".call", "maininst", "HoverOverNPCs", [("reg", None)])
    state(s, tag + ".")

def build(name):
    s = CStream()
    world = os.path.join(WORK, name + ".wld"); shutil.copyfile(SOURCE, world); os.chmod(world, 0o644)
    base(s, world)
    # the desktop client runs with its language loaded (en-US here): Lang.dialog texts and the GuideHelpText.Help_<n>
    # keys that Main.HelpText tests with Language.Exists all come from it
    s.callm2("setlang", "sfield", "SetLanguage", [("i32", 1)], static_type="Terraria.Localization.LanguageManager", static_field="Instance")
    s.new_player(); s.register(WHO); s.setf("player", "active", "bool", True)
    s.spawn(1); s.setf("Main", "myPlayer", "i32", WHO)
    for t, f, k in (("Terraria.Main", "dayTime", "bool"), ("Terraria.Main", "time", "f64"), ("Terraria.Main", "bloodMoon", "bool"),
                    ("Terraria.Main", "eclipse", "bool"), ("Terraria.Main", "raining", "bool"), ("Terraria.Main", "hardMode", "bool"),
                    ("Terraria.Main", "netMode", "i32"), ("Terraria.Main", "dedServ", "bool"), ("Terraria.Main", "maxTilesX", "i32"),
                    ("Terraria.Main", "maxTilesY", "i32"), ("Terraria.Player", "tileRangeX", "i32"), ("Terraria.Player", "tileRangeY", "i32"),
                    ("Terraria.Main", "helpText", "i32"), ("Terraria.Main", "maxNPCs", "i32")):
        s.gets("st:%s:%s" % (t, f), t, f, k)
    for i in range(40):
        for f, k in (("active", "bool"), ("type", "i32"), ("townNPC", "bool"), ("homeless", "bool"), ("position", "vec2"),
                     ("width", "i32"), ("height", "i32")):
            npc_reg(s, i); regf(s, f); regval(s, "npc%d.%s" % (i, f), k)
    s.dump_arr("arr:Terraria.Main:projHook", "Terraria.Main", "projHook", "bool")
    player_reg(s); regf(s, "width"); regval(s, "pl.width", "i32")
    player_reg(s); regf(s, "height"); regval(s, "pl.height", "i32")
    player_reg(s); regf(s, "position"); regval(s, "pl.spawnpos", "vec2")
    # the desktop draw frame of the Guide (the dedicated server leaves frame.Width at 0)
    npc_reg(s, GUIDE); regf(s, "frame"); regf(s, "Width"); regval(s, "guide.serverFrameWidth", "i32")
    npc_reg(s, GUIDE); regf(s, "frame"); regf(s, "Height"); regval(s, "guide.serverFrameHeight", "i32")
    # Rectangle(0, 0, 40, 56): the Hitbox of the inactive spare slot sized 40 x 56 (CALLM return -> L_VAL), stored into
    # Main.npc[1].frame with host op 85 REGSETFVAL (a boxed struct field cannot be edited in place by reflection)
    npc_reg(s, SPARE); regsetf(s, "active", "bool", False)
    npc_reg(s, SPARE); vec_set(s, "position", (0.0, 0.0))
    npc_reg(s, SPARE); regsetf(s, "width", "i32", FRAME_W)
    npc_reg(s, SPARE); regsetf(s, "height", "i32", FRAME_H)
    npc_reg(s, SPARE); s.callm2("framebox", "reg", "get_Hitbox", [], ret="reg")
    npc_reg(s, GUIDE); s.b += bytes([85]) + bstr("frame")
    guide(s, "guide.")
    return s, world

HELP_PRESSES = 0
# Help contexts: (inventory slot -> item type, player stats, static world flags, extra town NPCs)
HELP_CONTEXTS = [
    dict(name="fresh", inv={}, stats={}, flags={}, npcs=[], presses=110),
    dict(name="early", inv={10: (11, 20), 11: (38, 3), 12: (75, 2)}, stats={"statLifeMax": 200, "statManaMax": 40, "statDefense": 4},
         flags={("Terraria.WorldGen", "crimson"): True, ("Terraria.NPC", "downedBoss1"): True}, npcs=[17], presses=110),
    dict(name="hardmode", inv={10: (19, 10), 11: (174, 5), 12: (3347, 1)}, stats={"statLifeMax": 400, "statManaMax": 100, "statDefense": 30},
         flags={("Terraria.Main", "hardMode"): True, ("Terraria.NPC", "downedBoss1"): True, ("Terraria.NPC", "downedBoss2"): True,
                ("Terraria.NPC", "downedBoss3"): True, ("Terraria.NPC", "downedQueenBee"): True}, npcs=[550, 20], presses=110),
    dict(name="evil", inv={10: (38, 2), 11: (68, 5), 12: (0, 0)}, stats={"statLifeMax": 300, "statManaMax": 20, "statDefense": 15},
         flags={("Terraria.NPC", "downedBoss1"): True, ("Terraria.WorldGen", "shadowOrbSmashed"): True}, npcs=[], presses=110),
    dict(name="mech", inv={10: (1141, 1), 11: (1533, 1), 12: (22, 4)}, stats={"statLifeMax": 480, "statManaMax": 200, "statDefense": 40},
         flags={("Terraria.Main", "hardMode"): True, ("Terraria.NPC", "downedBoss1"): True, ("Terraria.NPC", "downedBoss2"): True,
                ("Terraria.NPC", "downedBoss3"): True, ("Terraria.NPC", "downedMechBoss1"): True, ("Terraria.NPC", "downedMechBoss2"): True,
                ("Terraria.NPC", "downedMechBoss3"): True, ("Terraria.NPC", "downedMechBossAny"): True, ("Terraria.NPC", "downedPlantBoss"): True,
                ("Terraria.NPC", "downedGoblins"): True},
         ore=111, npcs=[124, 207], presses=110),
    dict(name="late", inv={10: (0, 0), 11: (0, 0), 12: (0, 0)}, stats={"statLifeMax": 500, "statManaMax": 200, "statDefense": 70},
         flags={("Terraria.Main", "hardMode"): True, ("Terraria.NPC", "downedBoss1"): True, ("Terraria.NPC", "downedBoss2"): True,
                ("Terraria.NPC", "downedBoss3"): True, ("Terraria.NPC", "downedMechBossAny"): True, ("Terraria.NPC", "downedPlantBoss"): True,
                ("Terraria.NPC", "downedGolemBoss"): True, ("Terraria.NPC", "LunarApocalypseIsUp"): True, ("Terraria.WorldGen", "crimson"): True},
         ore=223, npcs=[], presses=110),
]
FLAG_READS = [("Terraria.Main", "hardMode"), ("Terraria.WorldGen", "crimson"), ("Terraria.WorldGen", "shadowOrbSmashed")] + \
    [("Terraria.NPC", f) for f in ("downedBoss1", "downedBoss2", "downedBoss3", "downedQueenBee", "downedMechBoss1", "downedMechBoss2",
     "downedMechBoss3", "downedMechBossAny", "downedPlantBoss", "downedGolemBoss", "downedGoblins", "downedPirates", "downedMartians",
     "downedFishron", "downedHalloweenTree", "downedHalloweenKing", "downedChristmasIceQueen", "downedChristmasTree",
     "downedChristmasSantank", "downedMoonlord", "LunarApocalypseIsUp", "downedDeerclops")]
SPAWNED = []

def apply_context(s, ci, ctx):
    for slot, (typ, stack) in ctx["inv"].items():
        s.setinv(slot, typ, stack)
    for f, v in ctx["stats"].items(): s.setf("player", f, "i32", v)
    for t, f in FLAG_READS: sets(s, t, f, "bool", ctx["flags"].get((t, f), False))       # every flag set, not inherited
    if "ore" in ctx: sets(s, "Terraria.WorldGen+SavedOreTiers", "Adamantite", "i32", ctx["ore"])
    for k, typ in enumerate(ctx["npcs"]):
        s.callm2("c%d.spawn%d" % (ci, k), "static", "NewNPC", [("null", None), ("i32", 33500 + 40 * k), ("i32", 4896), ("i32", typ), ("i32", 0),
                 ("f32", 0.0), ("f32", 0.0), ("f32", 0.0), ("f32", 0.0), ("i32", 255)], ret="i32", static_type="Terraria.NPC")

def restore_context(s):
    pass      # the contexts only add; the help presses come after every hover / chat probe

def help_inputs(s, p):
    for k in range(58):
        for f in ("type", "pick", "axe", "hammer", "shoot"):
            player_reg(s); regf(s, "inventory"); regidx(s, k); regf(s, f); regval(s, "%sinv%d.%s" % (p, k, f), "i32")
    player_reg(s); regf(s, "miscEquips"); regidx(s, 4); regf(s, "type"); regval(s, p + "misc4.type", "i32")
    for f in ("statLifeMax", "statManaMax", "statDefense", "difficulty", "anglerQuestsFinished", "wingsLogic"):
        player_reg(s); regf(s, f); regval(s, p + "pl." + f, "i32" if f != "difficulty" else "u8")
    player_reg(s); regf(s, "mount"); s.callm2(p + "pl.mountActive", "reg", "get_Active", [], ret="bool")
    for t, f in FLAG_READS: s.gets("%sflag.%s.%s" % (p, t.split(".")[-1], f), t, f, "bool")
    sf2reg(s, "Terraria.WorldGen+SavedOreTiers", "Adamantite"); regval(s, p + "oreAdamantite", "i32")
    for i in range(200):
        npc_reg(s, i); regf(s, "active"); regval(s, "%snpc%d.active" % (p, i), "bool")
        npc_reg(s, i); regf(s, "type"); regval(s, "%snpc%d.type" % (p, i), "i32")
        npc_reg(s, i); regf(s, "townNPC"); regval(s, "%snpc%d.townNPC" % (p, i), "bool")


if __name__ == "__main__":
    name = sys.argv[1]
    # pass 1: read the Guide's state so the edge probes can be placed around it
    s, world = build(name + "_pre")
    res, _ = run_named(name + "_pre", s); os.remove(world)
    pre = {}
    for t, v in res:
        if isinstance(v, dict) and "ret" in v: v = v["ret"]
        pre[t] = v
    f32 = lambda b: struct.unpack("<f", struct.pack("<I", b & 0xFFFFFFFF))[0]
    gx, gy = [f32(b) for b in pre["guide.position"]]
    gw, gh = pre["guide.width"], pre["guide.height"]
    pw, ph = pre["pl.width"], pre["pl.height"]
    print("guide position", gx, gy, "size", gw, gh, "server frame", pre["guide.serverFrameWidth"], pre["guide.serverFrameHeight"],
          "tileRange", pre["st:Terraria.Player:tileRangeX"], pre["st:Terraria.Player:tileRangeY"], "player", pw, ph)
    # hover rectangle (desktop frame): Bottom.X - frameW/2, Bottom.Y - frameH
    bx, by = int(gx + gw / 2), int(gy + gh)
    hx, hy = bx - FRAME_W // 2, by - FRAME_H
    cx, cy = hx + FRAME_W // 2, hy + FRAME_H // 2
    # the player stands on the Guide's ground line, left of it, inside reach
    ppx, ppy = gx - 40.0, gy + gh - ph
    s, world = build(name)
    seed = 1000
    probes = []
    def add(tag, kind, px, py, mx, my):
        global seed
        seed += 1
        probes.append(dict(tag=tag, kind=kind, px=px, py=py, mx=mx, my=my, seed=seed))
        hover(s, tag, px, py, mx, my, seed)
    # mouse at the hover-frame edges, player in reach
    for dx in (-1, 0, FRAME_W - 1, FRAME_W):
        add("mx%d" % dx, "mouse-x", ppx, ppy, hx + dx, cy)
    for dy in (-1, 0, FRAME_H - 1, FRAME_H):
        add("my%d" % dy, "mouse-y", ppx, ppy, cx, hy + dy)
    # player swept across the reach edges (mouse on the frame centre): horizontal both sides, vertical both sides
    for x in range(int(gx) - 140, int(gx) - 60):
        add("px%d" % x, "reach-x-left", float(x), ppy, cx, cy)
    for x in range(int(gx) + 60, int(gx) + 140):
        add("px%d" % x, "reach-x-right", float(x), ppy, cx, cy)
    for y in range(int(ppy) - 140, int(ppy) - 40):
        add("py%d" % y, "reach-y-up", ppx, float(y), cx, cy)
    for y in range(int(ppy) + 40, int(ppy) + 140):
        add("py%d" % y, "reach-y-down", ppx, float(y), cx, cy)
    # initial chat selection: the same in-reach click with 40 different streams
    for k in range(40):
        add("chat%d" % k, "chat", ppx, ppy, cx, cy)
    # Help: what GuideTip.Interact runs (between its sound and the portrait hop), in three contexts, each pressed
    # through two full wraps of the 1 .. 1200 cycle; the inputs Main.HelpText reads are recorded per context
    for ci, ctx in enumerate(HELP_CONTEXTS):
        apply_context(s, ci, ctx)
        help_inputs(s, "c%d." % ci)
        s.setf("Main", "helpText", "i32", 0)
        for k in range(ctx["presses"]):
            s.callm2("c%d.help%d.call" % (ci, k), "static", "HelpText", [], static_type="Terraria.Main")
            s.gets("c%d.help%d.helpText" % (ci, k), "Terraria.Main", "helpText", "i32")
            sf2reg(s, "Terraria.Main", "npcChatText"); regstr(s, "c%d.help%d.text" % (ci, k))
    restore_context(s)
    # close when out of range: talk (in reach), then Player.Update with the player one pixel further away each update
    hover(s, "close.start", ppx, ppy, cx, cy, 777)
    for k in range(120):
        place_player(s, ppx - k, ppy)
        s.swap("UpdatePlayers"); s.calli("Update", WHO)
        player_reg(s); regf(s, "position"); regval(s, "close%d.pos" % k, "vec2")
        state(s, "close%d." % k)
    # the chat panel's Close button: CloseChat.Interact -> Main.CloseNPCChatOrSign(false)
    hover(s, "closebtn.start", ppx, ppy, cx, cy, 778)
    s.callm2("closebtn.call", "static", "CloseNPCChatOrSign", [("bool", False)], static_type="Terraria.Main")
    state(s, "closebtn.")
    res, _ = run_named(name, s); os.remove(world)
    flat = {}
    for t, v in res:
        if isinstance(v, dict) and "ret" in v: v = v["ret"]
        flat[t] = v
    json.dump(dict(pre=pre, probes=probes, guide=dict(x=gx, y=gy, w=gw, h=gh, frameW=FRAME_W, frameH=FRAME_H),
                   player=dict(x=ppx, y=ppy, w=pw, h=ph), flat=flat), open(os.path.join(WORK, name + ".json"), "w"))
    started = [p["tag"] for p in probes if flat[p["tag"] + ".talkNPC"] == GUIDE]
    print(len(probes), "hover probes,", len(started), "started a chat")
    for kind in ("mouse-x", "mouse-y"):
        print(kind, [(p["tag"], flat[p["tag"] + ".talkNPC"]) for p in probes if p["kind"] == kind])
    for kind in ("reach-x-left", "reach-x-right", "reach-y-up", "reach-y-down"):
        ps = [p for p in probes if p["kind"] == kind]; prev = None
        for p in ps:
            v = flat[p["tag"] + ".talkNPC"]
            if v != prev: print(kind, p["tag"], v)
            prev = v
    for k in range(3): print("chat%d" % k, repr(flat["chat%d.text" % k])[:120])
    for ci, ctx in enumerate(HELP_CONTEXTS):
        seq = [flat["c%d.help%d.helpText" % (ci, k)] for k in range(ctx["presses"])]
        print("help context", ctx["name"], seq)
    for k in range(120):
        if flat["close%d.talkNPC" % k] != GUIDE:
            print("closed at close%d" % k, flat["close%d.pos" % k], repr(flat["close%d.text" % k])); break
