"""Whole-update original captures for the placed-candle hover and right click (real `Player.Update`, real world
stages, real lighting scan). Private copy of `.lake/original-candle-placement/timeline.py` with the frame's
`Main.MouseOversClear`, more recorded fields and the scenarios of this task.

Every update, in `Main.DoUpdate` / `DoUpdateInWorld_Inner` order:
  declared draw-phase leftovers (inputs): KeyStatus (MouseRight included), ScrollWheelDelta, mouseX/Y, screenPosition,
    mouseInterface, changeItem, playerInventory, Main.mouseRight, Main.mouseRightRelease (= the right button was up at
    the preceding draw, DoDraw IL_1b41..1b51), Main.mouseItem / inventory slot edits,
    Main.instance.currentNPCShowingChatBubble;
  `LocalPlayer.cursorItemIconReversed = false` (DoUpdate IL_0061) and **Main.MouseOversClear()** (DoUpdate IL_05ab);
  NPC.UpdateProtectedSpawnSlots; Main._gameUpdateCount = 65536 + tick;
  SwapRandom("UpdatePlayers"); **Main.player[1].Update(1)** (complete method: CopyInto, dropItemCheck, ...,
    LookForTileInteractions -> TileInteractionsCheck -> TileInteractionsMouseOver / TileInteractionsUse, ...,
    ItemCheck_ManageRightClickFeatures, ItemCheck, UpdateReleaseUseTile);
  UpdateWorld_SpawnNPCs; UpdateWorld_NPCs; UpdateWorld_Gores; UpdateWorld_Projectiles; UpdateWorld_Items; UpdateWorld_Time.
  (Dust, liquid, WorldGen.UpdateWorld and net stages are not run on this host. `Main.gameMenu` is true on this host,
   so `Dust.NewDust` returns before drawing a random number; `Main.dedServ` makes `SoundEngine.PlaySound` return null.
   The host gets the bestiary placeholder that lets LookForTileInteractions run on a dedicated build.)
Every declared draw: `Main.ProbeDrawLighting()` (clone of the DoDraw lighting instructions; real `Lighting.LightTiles`
  -> `LightingEngine.ProcessArea` -> `Main.UpdateSceneMetrics` -> `SceneMetrics.Scan`).

Declared fixture (applied before the fixture scan, identically by Replay.lean): player tile, immunity, inventory,
optional dead player, and the tile cells of the scenario written with SETTILE (type, frame, shape; no TileFrame).

usage: timeline.py SCENARIO
"""
import argparse
import json
import struct
from candlelib import *
from craftlib import bestiary_placeholder, regsetf

SHORTSWORD, PICKAXE, AXE = 3507, 3509, 3506
WATER, PEACE, SHADOW = 148, 3117, 5322
T_WATER, T_PEACE, T_SHADOW = 49, 372, 646
DIRT, WOOD = 2, 9
SCREEN = (1920, 1080)
PLAYER_TILE = (3246, 566)
REGION = (3236, 558, 3254, 570)          # tiles dumped after every update
KEYS = ["MouseLeft", "MouseRight", "Up", "Down", "Left", "Right", "Jump", "Inventory", "Throw",
        "HotbarPlus", "HotbarMinus"] + ["Hotbar%d" % i for i in range(1, 11)]
SLOTS = 60
PLAYER = dict(position="vec2", velocity="vec2", direction="i32", itemAnimation="i32", itemAnimationMax="i32",
              itemTime="i32", itemTimeMax="i32", reuseDelay="i32", controlUseItem="bool", releaseUseItem="bool",
              delayUseItem="bool", mouseInterface="bool", changeItem="i32", afkCounter="i32", immuneTime="i32",
              immune="bool", statLife="i32", statMana="i32", manaRegenCount="i32", dead="bool", noThrow="i32",
              releaseThrow="bool", controlThrow="bool", lastItemUseAttemptSuccess="bool", fallStart="i32",
              channel="bool", pendingItemReuse="bool", wet="bool", cursorItemIconEnabled="bool", toolTime="i32",
              cursorItemIconID="i32", cursorItemIconReversed="bool", cursorItemIconPush="i32",
              controlUseTile="bool", releaseUseTile="bool", tileInteractAttempted="bool",
              tileInteractionHappened="bool", respawnTimer="i32", altFunctionUse="i32")
SELECTION = ("selected", "hotbar", "buffered", "overridden")
ZONES = ("ZoneWaterCandle", "ZonePeaceCandle", "ZoneShadowCandle", "ZoneDungeon")
SLOT_FIELDS = {"active": "bool", "netID": "i32", "type": "i32", "position": "vec2"}

# Declared arena on the dungeon ledge of the fixture world. The natural floor is brick 44 at row 566
# (x 3245..3248); the natural alchemy table 355 stands at x 3251..3253, rows 564..566.
BRICK = 44
ARENA_TILES = (
    [dict(x=x, y=566, type=BRICK) for x in range(3238, 3245)]                                  # floor extension
    + [dict(x=3239 + i, y=564 + j, type=14, frameX=18 * i, frameY=18 * j) for i in range(3) for j in range(2)]  # table
    + [dict(x=3243 + i, y=565, type=18, frameX=18 * i, frameY=0) for i in range(2)]              # work bench
    + [dict(x=3249, y=564, type=19, frameX=36, frameY=0), dict(x=3250, y=564, type=19, frameX=18, frameY=0)]  # platforms
)
TABLE = [(3240, 563), (3241, 563)]        # reachable cells over the table (3239 is one column out of reach)
TABLE_FAR = (3239, 563)
BENCH = [(3243, 564), (3244, 564)]
PLATFORM = [(3249, 563), (3250, 563)]
AIR = (3248, 561)                         # empty cell in reach, nothing interactable
FAR_AIR = (3238, 560)                     # empty cell out of reach


def candle(cell, tile, frame_x=0, **more):
    return dict(x=cell[0], y=cell[1], type=tile, frameX=frame_x, frameY=0, **more)


def platform(cell):
    return dict(x=cell[0], y=cell[1], type=19, frameX=90, frameY=0)


def camera_for(tile):
    x, y = tile
    return [x * 16 - 2 + 10 - SCREEN[0] // 2, y * 16 - 42 + 21 - SCREEN[1] // 2]


CAMERA = camera_for(PLAYER_TILE)


def aim(cell, dx=8, dy=8):
    """Screen pixel of a world tile under the declared camera."""
    return [cell[0] * 16 + dx - CAMERA[0], cell[1] * 16 + dy - CAMERA[1]]


class Timeline:
    def __init__(self, name, description, inventory, tiles=(), mouse=None):
        self.sc = dict(name=name, description=description, world=str(WORLD_FIXTURE.relative_to(HERE.parent)),
                       playerTile=list(PLAYER_TILE), immuneTime=1_000_000, screen=list(SCREEN), ticks=[],
                       inventory=[list(x) for x in inventory], tiles=[dict(t) for t in list(ARENA_TILES) + list(tiles)],
                       region=list(REGION), bestiaryPlaceholder=True)
        self.mouse = list(mouse) if mouse is not None else aim(FAR_AIR)
        self.inventory_open = False

    def tick(self, n=1, keys=(), wheel=0, ui=False, inv=None, change=None, cursor=None, slots=(), draws=1,
             at=None, mouse=None, bubble=-1):
        if inv is not None:
            self.inventory_open = inv
        if at is not None:
            self.mouse = aim(at)
        if mouse is not None:
            self.mouse = list(mouse)
        for i in range(n):
            first = i == 0
            self.sc["ticks"].append(dict(
                keys=sorted(keys), wheel=wheel if first else 0, scrollWheelDelta=-120 * wheel if first else 0,
                mouseInterface=ui, inventoryOpen=self.inventory_open,
                changeItem=change if first else None, cursor=list(cursor) if (cursor is not None and first) else None,
                slots=[list(x) for x in slots] if first else [], mouse=list(self.mouse), camera=list(CAMERA),
                draws=draws, drawsBefore=0, between=None, mouseRight="MouseRight" in keys, chatBubble=bubble))
        return self

    def done(self):
        # Main.mouseRightRelease as the preceding draw left it: the right button was up at that draw.
        previous = False
        for tick in self.sc["ticks"]:
            tick["mouseRightRelease"] = not previous
            previous = tick["mouseRight"]
        return self.sc


L = ["MouseLeft"]
R = ["MouseRight"]


def hotbar(n):
    return ["Hotbar%d" % n]


BASE = [(0, SHORTSWORD, 1), (1, PICKAXE, 1), (2, AXE, 1), (9, DIRT, 50)]


def peace_toggle():
    t = Timeline("peace_toggle", "One fixture Peace Candle on the work bench: hover, one press turns it off "
                 "(PeaceCandleCount, ZonePeaceCandle and Buff 157 leave through the real scene scan), a press turns "
                 "it on again, a held button toggles once, presses separated by one released update each toggle, "
                 "then the cursor leaves", BASE, tiles=[candle(BENCH[0], T_PEACE)])
    t.tick(6)
    t.tick(6, at=BENCH[0])                 # hover only
    t.tick(1, keys=R)                      # off
    t.tick(45)
    t.tick(1, keys=R)                      # on
    t.tick(45)
    t.tick(14, keys=R)                     # held: one toggle
    t.tick(3)
    for _ in range(3):                     # press / release every other update
        t.tick(1, keys=R)
        t.tick(1)
    t.tick(2, keys=R)                      # two updates down, one up, one down
    t.tick(1)
    t.tick(1, keys=R)
    t.tick(30)
    t.tick(5, at=AIR)                      # the cursor leaves the candle
    return t.done()


def shadow_toggle():
    t = Timeline("shadow_toggle", "Two fixture Shadow Candles: the first off leaves ShadowCandleCount 1 and the "
                 "zone, the second off removes ZoneShadowCandle and Buff 350; on again in the other order",
                 BASE, tiles=[candle(BENCH[0], T_SHADOW), candle(BENCH[1], T_SHADOW)])
    t.tick(6)
    t.tick(3, at=BENCH[0])
    t.tick(1, keys=R)                      # A off
    t.tick(30)
    t.tick(3, at=BENCH[1])
    t.tick(1, keys=R)                      # B off: none left
    t.tick(40)
    t.tick(1, keys=R)                      # B on
    t.tick(40)
    t.tick(2, at=BENCH[0])
    t.tick(10, keys=R)                     # A on, held
    t.tick(20)
    return t.done()


def water_toggle():
    t = Timeline("water_toggle", "A Water Candle placed with the item on the work bench, then right clicks with the "
                 "shortsword selected (natural water candles nearby keep ZoneWaterCandle; WaterCandleCount moves)",
                 BASE + [(5, WATER, 3)])
    t.tick(2)
    t.tick(1, keys=hotbar(6))
    t.tick(3, at=BENCH[0])
    t.tick(1, keys=L)                      # placed in this update: not hovered by this update's LookForTileInteractions
    t.tick(20)
    t.tick(1, keys=hotbar(1))
    t.tick(4)
    t.tick(1, keys=R)                      # off
    t.tick(12)
    t.tick(1, keys=R)                      # on
    t.tick(12)
    t.tick(6, keys=R)                      # held
    t.tick(8)
    return t.done()


# The interaction rectangle with the player standing on tile (3246, 566): columns 3240..3252, rows 560..568.
EDGE_IN = [(3240, 563), (3252, 563), (3242, 560), (3241, 568), (3240, 560), (3252, 568)]
EDGE_OUT = [(3239, 563), (3253, 563), (3243, 559), (3242, 569), (3239, 560), (3252, 569)]


def range_edges():
    t = Timeline("range_edges", "Peace Candles on the last column / row inside the interaction rectangle and on the "
                 "first one outside it, on all four sides and two corners: hover three updates, press, release",
                 BASE, tiles=[candle(c, T_PEACE) for c in EDGE_IN + EDGE_OUT])
    t.tick(4)
    for cell in [x for pair in zip(EDGE_IN, EDGE_OUT) for x in pair]:
        t.tick(3, at=cell)
        t.tick(1, keys=R)
        t.tick(2)
    t.tick(3, at=FAR_AIR)
    return t.done()


def walk_edge():
    t = Timeline("walk_edge", "The cursor rests on a Peace Candle in the last column in range while the player walks "
                 "right (out of range) and back: which position the range test reads; a press out of range, the "
                 "button held while walking back in, a fresh press in range",
                 BASE, tiles=[candle(TABLE[0], T_PEACE)])
    t.tick(3, at=TABLE[0])
    t.tick(10, keys=["Right"])
    t.tick(1, keys=["Right"] + R)          # out of range
    t.tick(3)
    t.tick(4, keys=["Left"])
    t.tick(26, keys=["Left"] + R)          # held while the candle comes back into range
    t.tick(2, keys=["Left"])
    t.tick(1, keys=["Left"] + R)           # fresh press in range, still walking
    t.tick(12)
    return t.done()


def jump_edge():
    t = Timeline("jump_edge", "The cursor rests on a Peace Candle one row above the interaction rectangle; a jump "
                 "brings it into range for part of the arc (hover per update, one press while airborne)",
                 BASE, tiles=[candle((3243, 559), T_PEACE), platform((3243, 560))])
    t.tick(3, at=(3243, 559))
    t.tick(1, keys=R)                      # standing: out of range
    t.tick(3)
    t.tick(9, keys=["Jump"])
    t.tick(1, keys=["Jump"] + R)           # airborne press
    t.tick(12, keys=["Jump"])
    t.tick(40)
    t.tick(1, keys=R)                      # standing again
    t.tick(4)
    return t.done()


def ui_press():
    t = Timeline("ui_press", "mouseInterface and releaseUseTile: a press after updates over an interface does "
                 "nothing; a press in the first update whose preceding draw set mouseInterface still toggles; a "
                 "button held from the interface into the world does not toggle; hover writes are not gated",
                 BASE, tiles=[candle(BENCH[0], T_PEACE)])
    t.tick(3, at=BENCH[0])
    t.tick(4, ui=True)
    t.tick(3, ui=True, keys=R)             # nothing
    t.tick(2, ui=True)
    t.tick(2)
    t.tick(1, keys=R)                      # toggles
    t.tick(4)
    t.tick(1, ui=True, keys=R)             # first interface update: releaseUseTile is still true
    t.tick(3, ui=True, keys=R)
    t.tick(5, keys=R)                      # held into the world
    t.tick(1)
    t.tick(1, ui=True)                     # one interface update, then a press right after it
    t.tick(1, keys=R)
    t.tick(6)
    return t.done()


def swing_press():
    t = Timeline("swing_press", "Right click during item animations: a shortsword stab, a pickaxe swing at air, both "
                 "buttons in one update, and with the Peace Candle item selected (hover while holding a placeable, "
                 "press, both buttons, press while the left button is held)",
                 BASE + [(4, PEACE, 5)], tiles=[candle(BENCH[0], T_PEACE)])
    t.tick(3, at=AIR)
    t.tick(1, keys=L)                      # stab
    t.tick(2, at=BENCH[0])
    t.tick(1, keys=R)                      # toggle during the stab
    t.tick(20)
    t.tick(1, keys=hotbar(2))              # pickaxe
    t.tick(3, at=AIR)
    t.tick(1, keys=L)                      # swing at air
    t.tick(3, at=BENCH[0])
    t.tick(1, keys=R)
    t.tick(22)
    t.tick(1, keys=hotbar(1))
    t.tick(4)
    t.tick(1, keys=L + R)                  # both buttons, shortsword
    t.tick(22)
    t.tick(1, keys=hotbar(5))              # the candle item
    t.tick(5)
    t.tick(1, keys=R)
    t.tick(4)
    t.tick(1, keys=L + R)                  # the item starts (the occupied cell takes no candle) and the tile toggles
    t.tick(20)
    t.tick(8, keys=L)
    t.tick(1, keys=L + R)
    t.tick(8, keys=L)
    t.tick(20)
    return t.done()


def inventory_cursor():
    t = Timeline("inventory_cursor", "Inventory open with a cursor item: hovered for an update before the press, "
                 "noThrow blocks the cursor drop and the candle toggles; leaving and pressing in one update is "
                 "swallowed; arriving and pressing in one update drops the item and does not toggle",
                 BASE, tiles=[candle(BENCH[0], T_PEACE)])
    t.tick(3, inv=True, at=AIR)
    t.tick(1, cursor=[DIRT, 50], slots=[[9, 0, 0]])
    t.tick(3)
    t.tick(4, at=BENCH[0])                 # hover: noThrow 2 after every update
    t.tick(1, keys=R)                      # toggles, nothing dropped
    t.tick(6)
    t.tick(1, keys=R, at=AIR)              # left the candle in this update: still blocked
    t.tick(2, keys=R)
    t.tick(4)
    t.tick(1, keys=R, at=BENCH[0])         # arrived in this update: the drop happens first
    t.tick(14)
    t.tick(1, keys=R)                      # empty cursor: toggles
    t.tick(6)
    return t.done()


def inventory_throw():
    t = Timeline("inventory_throw", "Inventory open, cursor empty, candle hovered (noThrow 2): the Throw key still "
                 "drops the selected item (dropItemCheck IL_01e3..01f1), and a right click in the same update toggles",
                 BASE, tiles=[candle(BENCH[0], T_PEACE)])
    t.tick(3, inv=True, at=BENCH[0])
    t.tick(1, keys=["Throw"] + R)
    t.tick(16)
    t.tick(1, keys=R)
    t.tick(4, inv=False)
    return t.done()


def dead_player():
    t = Timeline("dead_player", "A declared dead local player (respawn far away): the candle under the cursor is "
                 "neither hovered nor toggled", BASE, tiles=[candle(BENCH[0], T_PEACE)])
    t.sc["death"] = dict(respawnTimer=600)
    t.tick(4, at=BENCH[0])
    t.tick(3, keys=R)
    t.tick(3)
    t.tick(1, keys=R)
    t.tick(4)
    return t.done()


def already_off():
    t = Timeline("already_off", "Fixture candles that start unlit: a Shadow Candle with frameX 18 and a Peace Candle "
                 "with frameX 36 (the rule is `frameX > 0 ? -18 : +18`, IL_0ca6..0ccd): hover shows the same icon, "
                 "presses bring the zones in", BASE,
                 tiles=[candle(BENCH[0], T_SHADOW, 18), candle(BENCH[1], T_PEACE, 36)])
    t.tick(6)
    t.tick(4, at=BENCH[0])
    t.tick(1, keys=R)                      # shadow 18 -> 0
    t.tick(30)
    t.tick(3, at=BENCH[1])
    t.tick(1, keys=R)                      # peace 36 -> 18
    t.tick(20)
    t.tick(1, keys=R)                      # 18 -> 0
    t.tick(30)
    t.tick(1, keys=R)                      # 0 -> 18
    t.tick(30)
    return t.done()


def actuated_candle():
    t = Timeline("actuated_candle", "A fixture Peace Candle with the inActive bit: TileInteractionsCheck tests "
                 "active(), not nactive()", BASE, tiles=[candle(BENCH[0], T_PEACE, inActive=True)])
    t.tick(6)
    t.tick(4, at=BENCH[0])
    t.tick(1, keys=R)
    t.tick(30)
    t.tick(1, keys=R)
    t.tick(30)
    return t.done()


def chat_bubble():
    t = Timeline("chat_bubble", "Main.instance.currentNPCShowingChatBubble declared >= 0 with talkNPC == -1 "
                 "(LookForTileInteractions IL_00b3..00d9): the press is taken as an NPC interaction and the candle "
                 "under the cursor does not toggle", BASE, tiles=[candle(BENCH[0], T_PEACE)])
    t.tick(3, at=BENCH[0])
    t.tick(2, bubble=0)
    t.tick(1, keys=R, bubble=0)
    t.tick(2, keys=R, bubble=0)
    t.tick(2, bubble=0)
    t.tick(2)
    t.tick(1, keys=R)                      # no bubble: toggles
    t.tick(3)
    t.tick(1, keys=R, bubble=0)
    t.tick(2, keys=R)                      # still held after the bubble went away
    t.tick(4)
    return t.done()


def first_update_press():
    t = Timeline("first_update_press", "The right button is down in the very first update after the world was "
                 "entered (a new Player's releaseUseTile)", BASE, tiles=[candle(BENCH[0], T_PEACE)],
                 mouse=aim(BENCH[0]))
    t.tick(2, keys=R)
    t.tick(2)
    t.tick(1, keys=R)
    t.tick(3)
    return t.done()


ALL = dict(peace_toggle=peace_toggle, shadow_toggle=shadow_toggle, water_toggle=water_toggle, range_edges=range_edges,
           walk_edge=walk_edge, jump_edge=jump_edge, ui_press=ui_press, swing_press=swing_press,
           inventory_cursor=inventory_cursor, inventory_throw=inventory_throw, dead_player=dead_player,
           already_off=already_off, actuated_candle=actuated_candle, chat_bubble=chat_bubble,
           first_update_press=first_update_press)


def keys(s, pressed):
    s.b += bytes([68]) + bstr("Terraria.GameInput.PlayerInput, TerrariaServer") + bstr("Triggers")
    s.b += bytes([69]) + bstr("Current") + bytes([69]) + bstr("KeyStatus")
    for k in KEYS:
        s.callm2("ks", "reg", "set_Item", [("str", k), ("bool", k in pressed)])


def player(s, label):
    for name, kind in PLAYER.items():
        player_reg(s); regf(s, name); regval(s, f"{label}.{name}", kind)
    for name in SELECTION:
        player_reg(s); regf(s, "selectedItemState"); regf(s, name); regval(s, f"{label}.sel.{name}", "i32")
    player_reg(s); s.callm2(label + ".selectedItem", "reg", "get_selectedItem", [], ret="i32")
    player_reg(s); s.callm2(label + ".held", "reg", "get_HeldItem", [], ret="reg")
    regf(s, "type"); regval(s, label + ".heldType", "i32")
    for zone in ZONES:
        player_reg(s); s.callm2(f"{label}.{zone}", "reg", "get_" + zone, [], ret="bool")
    for i in range(44):
        s.getf_idx(f"{label}.buffType{i}", "player", "buffType", i)
        s.getf_idx(f"{label}.buffTime{i}", "player", "buffTime", i)
    s.dumpinv(label + ".inventory")
    s.mouseitem(label + ".mouseItem")
    for name, kind in (("blockMouse", "bool"), ("playerInventory", "bool"), ("renderNow", "bool"),
                       ("renderCount", "i32"), ("mapDelay", "i32")):
        s.gets(f"{label}.Main.{name}", "Terraria.Main", name, kind)
    for name in ("tileTargetX", "tileTargetY"):
        s.gets(f"{label}.{name}", "Terraria.Player", name, "i32")
    for name in ("mouseRight", "mouseRightRelease"):
        s.gets(f"{label}.Main.{name}", "Terraria.Main", name, "bool")
    player_reg(s); regf(s, "cursorItemIconText"); regstr(s, label + ".cursorItemIconText")


def lighting(s, label):
    sf2reg(s, "Terraria.Lighting", "_activeEngine"); regf(s, "_state"); regstr(s, label + ".engineState")
    for name, kind in (("renderNow", "bool"), ("renderCount", "i32"), ("mapDelay", "i32")):
        s.gets(f"{label}.{name}", "Terraria.Main", name, kind)

    def metrics():
        s.callm2("_m", "static", "get_SceneMetrics", [], ret="reg", static_type="Terraria.Main")
    metrics(); s.callm2("_t", "reg", "get_LastScanTime", [], ret="reg"); regstr(s, label + ".lastScanTime")
    metrics(); s.callm2("_c", "reg", "get_Center", [], ret="reg"); regval(s, label + ".center", "vec2")
    for zone in ZONES[:3]:
        metrics(); regf(s, zone); regval(s, f"{label}.{zone}", "bool")
    for name in ("WaterCandleCount", "PeaceCandleCount", "ShadowCandleCount", "DungeonTileCount"):
        metrics(); s.callm2(f"{label}.{name}", "reg", "get_" + name, [], ret="i32")


def build(world, sc):
    s = load_world(world)
    s.setf("Main", "ignoreErrors", "bool", False)
    s.callstatic("Terraria.Lighting", "Initialize")
    s.callstatic("Terraria.Main", "ProbeInitUnloadedGoreAssets")
    x, y = sc["playerTile"]
    px, py = x * 16 - 2, y * 16 - 42
    s.setf("player", "position", "vec2", (px, py))
    s.setf("player", "velocity", "vec2", (0, 0))
    s.setf("player", "fallStart", "i32", py // 16)
    s.setf("player", "immune", "bool", True)
    s.setf("player", "immuneTime", "i32", sc["immuneTime"])
    for slot, item, stack in sc["inventory"]:
        s.setinv(slot, item, stack)
    for cell in sc["tiles"]:
        set_tile(s, cell)
    if sc.get("bestiaryPlaceholder"):
        bestiary_placeholder(s)
    if sc.get("death"):
        # Declared dead local player: KillMe's lasting fields only.
        s.setf("player", "dead", "bool", True)
        s.setf("player", "statLife", "i32", 0)
        s.setf("player", "respawnTimer", "i32", sc["death"]["respawnTimer"])
    w, h = sc["screen"]
    s.setf("Main", "screenWidth", "i32", w)
    s.setf("Main", "screenHeight", "i32", h)
    s.setf("Main", "mapEnabled", "bool", True)
    s.setf("Main", "screenPosition", "vec2", tuple(map(float, sc["ticks"][0]["camera"])))
    scan(s, "fixture")
    player_reg(s)
    s.callm2("fixtureBiomes", "reg", "UpdateBiomes", [])
    s.setf("Main", "renderNow", "bool", True)
    sf2reg(s, "Terraria.Main", "_gameUpdateCount"); regstr(s, "guc0")
    player(s, "start")
    lighting(s, "start.light")
    counters(s, "start")
    region = sc["region"]
    s.dump2("start.tiles", *region)
    for i in range(SLOTS):
        for name, kind in SLOT_FIELDS.items():
            npc_reg(s, i); regf(s, name); regval(s, f"start.n{i}.{name}", kind)
    for stream in STREAMS:
        s.swap(stream)
        rng(s, f"start.{stream}.")
    for index, tick in enumerate(sc["ticks"], 1):
        k = str(index)
        keys(s, set(tick["keys"]))
        sets(s, "Terraria.GameInput.PlayerInput", "ScrollWheelDelta", "i32", tick["scrollWheelDelta"])
        s.setf("Main", "screenPosition", "vec2", tuple(map(float, tick["camera"])))
        s.setf("Main", "mouseX", "i32", tick["mouse"][0])
        s.setf("Main", "mouseY", "i32", tick["mouse"][1])
        s.setf("player", "mouseInterface", "bool", tick["mouseInterface"])
        s.setf("Main", "playerInventory", "bool", tick["inventoryOpen"])
        s.setf("Main", "mouseRight", "bool", tick.get("mouseRight", False))
        s.setf("Main", "mouseRightRelease", "bool", tick.get("mouseRightRelease", False))
        sf2reg(s, "Terraria.Main", "instance"); regsetf(s, "currentNPCShowingChatBubble", "i32", tick["chatBubble"])
        if tick["changeItem"] is not None:
            s.setf("player", "changeItem", "i32", tick["changeItem"])
        for slot, item, stack in tick["slots"]:
            s.setinv(slot, item, stack)
        if tick["cursor"] is not None:
            s.setmouse(*tick["cursor"])
        # Main.DoUpdate IL_005b..0061 and IL_05ab, before DoUpdateInWorld.
        player_reg(s); regsetf(s, "cursorItemIconReversed", "bool", False)
        s.callstatic("Terraria.Main", "MouseOversClear")
        s.callstatic("Terraria.NPC", "UpdateProtectedSpawnSlots")
        s.b += (bytes([84]) + bstr("Terraria.Main, TerrariaServer") + bstr("_gameUpdateCount")
                + struct.pack("<I", GUC0 + index))
        s.swap("UpdatePlayers")
        s.calli("Update", WHO)
        rng(s, k + ".UpdatePlayers.")
        player(s, k)
        counters(s, k)
        s.dump2(k + ".tiles", *region)
        s.swap("SpawnNPCs")
        s.callm("spawn", "maininst", "UpdateWorld_SpawnNPCs", [])
        s.swap("SpawnNPC")
        rng(s, k + ".SpawnNPC.")
        s.swap("UpdateNPCs")
        s.callm("npc", "maininst", "UpdateWorld_NPCs", [])
        rng(s, k + ".UpdateNPCs.")
        for i in range(SLOTS):
            for name, kind in SLOT_FIELDS.items():
                npc_reg(s, i); regf(s, name); regval(s, f"{k}.n{i}.{name}", kind)
        s.swap("UpdateGores")
        s.callm("gores", "maininst", "UpdateWorld_Gores", [])
        s.swap("UpdateProjectiles")
        s.callm("projectiles", "maininst", "UpdateWorld_Projectiles", [])
        s.swap("UpdateItems")
        s.callm("worldItems", "maininst", "UpdateWorld_Items", [])
        s.items(k + ".items")
        s.swap("UpdateTime")
        s.callm("time", "maininst", "UpdateWorld_Time", [])
        rng(s, k + ".UpdateTime.")
        for d in range(tick["draws"]):
            s.setf("Main", "screenPosition", "vec2", tuple(map(float, tick["camera"])))
            s.callm("draw", "maininst", "ProbeDrawLighting", [])
            lighting(s, f"{k}.draw{d}")
    return s


def capture(run, sc):
    world = fixture_copy(run, HERE.parent / sc["world"])
    world_hash = sha(world)
    host = make_host(run)
    add_instrumentation(run, host)
    s = build(world, sc)
    binary, log = native_process(host, run, s.end())
    assert sha(world) == world_hash
    flat = flatten(s.decode(binary))
    assert flat["guc0"] == str(GUC0), flat["guc0"]
    region = sc["region"]

    def table(label):
        return dict(table=[flat[f"{label}.rng{i}"] for i in range(56)], index=flat[f"{label}.cursor"])

    def count(label):
        return {name: flat[f"{label}.count.{name}"] for name in COUNTERS}

    def player_at(label):
        out = {name: bits(flat[f"{label}.{name}"]) for name in PLAYER}
        out["selection"] = {name: flat[f"{label}.sel.{name}"] for name in SELECTION}
        out["selectedItem"] = flat[label + ".selectedItem"]
        out["heldType"] = flat[label + ".heldType"]
        out.update({zone: flat[f"{label}.{zone}"] for zone in ZONES})
        out["buffType"] = [flat[f"{label}.buffType{i}"] for i in range(44)]
        out["buffTime"] = [flat[f"{label}.buffTime{i}"] for i in range(44)]
        out["inventory"] = [list(x) for x in flat[label + ".inventory"]]
        out["mouseItem"] = list(flat[label + ".mouseItem"])
        out.update({name: flat[f"{label}.Main.{name}"] for name in ("blockMouse", "playerInventory", "renderNow", "renderCount", "mapDelay")})
        out["tileTargetX"], out["tileTargetY"] = flat[label + ".tileTargetX"], flat[label + ".tileTargetY"]
        out["mouseRight"], out["mouseRightRelease"] = flat[label + ".Main.mouseRight"], flat[label + ".Main.mouseRightRelease"]
        out["cursorItemIconText"] = flat[label + ".cursorItemIconText"]
        return out

    def light_at(label):
        out = {name: flat[f"{label}.{name}"] for name in ("engineState", "renderNow", "renderCount", "mapDelay")}
        out["lastScanTime"] = int(flat[label + ".lastScanTime"])
        out["center"] = bits(flat[label + ".center"])
        out.update({name: flat[f"{label}.{name}"] for name in ZONES[:3] + ("WaterCandleCount", "PeaceCandleCount", "ShadowCandleCount", "DungeonTileCount")})
        return out

    def slots(label):
        return [{name: bits(flat[f"{label}.n{i}.{name}"]) for name in SLOT_FIELDS} for i in range(SLOTS)]

    def tiles(label):
        # Only cells that differ from the start dump are stored per update; the start dump is complete.
        return cell_rows(flat[label + ".tiles"], region)

    start_tiles = tiles("start")
    rows = []
    previous = start_tiles
    for index, tick in enumerate(sc["ticks"], 1):
        k = str(index)
        now = tiles(k)
        changed = [cell for cell, old in zip(now, previous) if cell != old]
        previous = now
        rows.append(dict(tick=index, input=tick, player=player_at(k), count=count(k),
                         rng={name: table(f"{k}.{name}") for name in STREAMS},
                         slots=slots(k), items=flat[k + ".items"], tilesChanged=changed,
                         draws=[light_at(f"{k}.draw{d}") for d in range(tick["draws"])]))
    report = dict(scenario=sc["name"], description=sc["description"], world=sc["world"], worldSha256=world_hash,
                  loadSeed=LOAD_SEED, gameUpdateCount0=GUC0, playerTile=sc["playerTile"],
                  immuneTime=sc["immuneTime"], inventory=sc["inventory"], screen=sc["screen"], tiles=sc["tiles"],
                  death=sc.get("death"),
                  region=region, serverSha256=sha(RESOURCES / "TerrariaServer.exe"),
                  start=dict(player=player_at("start"), light=light_at("start.light"), slots=slots("start"),
                             count=count("start"), tiles=start_tiles,
                             streams={name: table(f"start.{name}") for name in STREAMS}),
                  rows=rows)
    exclusive(run / "native.json", json.dumps(report, separators=(",", ":")).encode())
    last = rows[-1]["count"]
    print(sc["name"], "ticks", len(rows), "LookForTileInteractions", last["LookForTileInteractions"],
          "MouseOver", last["TileInteractionsMouseOver"], "Use", last["TileInteractionsUse"],
          "SendTileSquare", last["SendTileSquare"], "PlaySound", last["PlaySound"], "TileFrame", last["TileFrame"],
          "SquareTileFrame", last["SquareTileFrame"], "KillTile", last["KillTile"], "NewDust", last["NewDust"],
          "DropSelectedItem", last["DropSelectedItem"], "tile changes", sum(len(r["tilesChanged"]) for r in rows))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("scenario", choices=sorted(ALL))
    args = p.parse_args()
    sc = ALL[args.scenario]()
    with private_run("run-" + args.scenario) as run:
        print("capturing", run, flush=True)
        exclusive(run / "scenario.json", json.dumps(sc, indent=1).encode())
        capture(run, sc)
