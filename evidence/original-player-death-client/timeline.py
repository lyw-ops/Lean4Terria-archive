"""Continuous original-desktop candle client-branch captures.

The declared frame protocol calls complete Player.Update, original world SpawnNPCs,
NPCs/Gores/Projectiles/Items/Dust/Time stages, then original extracted DoDraw lighting
instructions. It carries every object's internal state and named RNG forward.
Only declared user inputs/camera/UI flags are set each tick; no per-tick answer or
RNG reset is used. All five recorded streams include all 56 integers and cursor.

Default source is the physical original Terraria.exe, identity-renamed only for
legacy RPC binding. dedServ=false, gameMenu=false, ordinary Bestiary UI mismatch,
normal FocusHelper.IsSelectedApplication=true. Audio support is an explicit flag.
Private FNA platform/window/audio seams and one-time resource/camera initial-state
projections are documented in REPORT.md; this is not full GPU/audio application
startup and does not execute the complete Main.DoUpdateInWorld_Inner or DrawDust.

usage: timeline.py SCENARIO [--audio] [--server-image] [--dedicated]
"""
import argparse
import json
import struct
from candlelib import *
from craftlib import bestiary_placeholder

SHORTSWORD, PICKAXE, AXE = 3507, 3509, 3506
WATER, PEACE, SHADOW = 148, 3117, 5322
DIRT, WOOD = 2, 9
SCREEN = (1920, 1080)
PLAYER_TILE = (3246, 566)
REGION = (3236, 558, 3254, 568)          # tiles dumped after every update
KEYS = ["MouseLeft", "MouseRight", "Up", "Down", "Left", "Right", "Jump", "Inventory", "Throw",
        "HotbarPlus", "HotbarMinus"] + ["Hotbar%d" % i for i in range(1, 11)]
SLOTS = 60
PLAYER = dict(position="vec2", velocity="vec2", direction="i32", itemAnimation="i32", itemAnimationMax="i32",
              itemTime="i32", itemTimeMax="i32", reuseDelay="i32", controlUseItem="bool", releaseUseItem="bool",
              delayUseItem="bool", mouseInterface="bool", changeItem="i32", afkCounter="i32", immuneTime="i32",
              immune="bool", statLife="i32", statMana="i32", manaRegenCount="i32", dead="bool", noThrow="i32",
              releaseThrow="bool", controlThrow="bool", lastItemUseAttemptSuccess="bool", fallStart="i32",
              channel="bool", pendingItemReuse="bool", wet="bool", cursorItemIconEnabled="bool", toolTime="i32",
              # equipment supplement: what Player.Update leaves in the stat fields
              statDefense="i32", statLifeMax="i32", statLifeMax2="i32", statManaMax="i32", statManaMax2="i32",
              lifeRegen="i32", lifeRegenCount="i32", lifeRegenTime="f32", manaRegen="i32", moveSpeed="f32",
              maxRunSpeed="f32", accRunSpeed="f32", runAcceleration="f32", runSlowdown="f32", jump="i32",
              noKnockback="bool", noFallDmg="bool", jumpBoost="bool", extraAccessorySlots="i32",
              # hurt supplement
              lavaWet="bool", lavaTime="i32", breath="i32", onFire="bool", voiceVariant="i32",
              # death supplement (the corpse and coin fields are in the recorder's afterPlayer snapshot)
              respawnTimer="i32", numberOfDeathsPVE="i32", immuneAlpha="i32",
              # luck supplement
              luck="f32", torchLuck="f32", luckyTorchCounter="i32", nearbyTorches="i32", equipmentBasedLuckBonus="f32")
SELECTION = ("selected", "hotbar", "buffered", "overridden")
ZONES = ("ZoneWaterCandle", "ZonePeaceCandle", "ZoneShadowCandle", "ZoneDungeon")
SLOT_FIELDS = {"active": "bool", "netID": "i32", "type": "i32", "position": "vec2"}

# Declared arena on the dungeon ledge of the fixture world. The natural floor is brick 44 at row 566
# (x 3245..3248); the natural alchemy table 355 stands at x 3251..3253.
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
GROUND = (3242, 565)                      # over the bare brick floor
AIR = (3249, 561)                         # nothing below
OCCUPIED = (3243, 565)                    # the work bench itself


def camera_for(tile):
    x, y = tile
    return [x * 16 - 2 + 10 - SCREEN[0] // 2, y * 16 - 42 + 21 - SCREEN[1] // 2]


CAMERA = camera_for(PLAYER_TILE)


def aim(cell, dx=8, dy=8):
    """Screen pixel of a world tile under the declared camera."""
    return [cell[0] * 16 + dx - CAMERA[0], cell[1] * 16 + dy - CAMERA[1]]


class Timeline:
    def __init__(self, name, description, inventory, tiles=ARENA_TILES, mouse=(1100, 400)):
        self.sc = dict(name=name, description=description, world=str(WORLD_FIXTURE.relative_to(HERE.parent)),
                       playerTile=list(PLAYER_TILE), immuneTime=1_000_000, screen=list(SCREEN), ticks=[],
                       inventory=[list(x) for x in inventory], tiles=[dict(t) for t in tiles], region=list(REGION))
        self.mouse = list(mouse)
        self.inventory_open = False

    def tick(self, n=1, keys=(), wheel=0, ui=False, inv=None, change=None, cursor=None, slots=(), draws=1,
             at=None, mouse=None):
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
                draws=draws, drawsBefore=0, between=None, mouseRight="MouseRight" in keys,
                mouseRightRelease="MouseRight" in keys and first))
        return self

    def done(self):
        return self.sc


L = ["MouseLeft"]


def hotbar(n):
    return ["Hotbar%d" % n]


BASE = [(0, SHORTSWORD, 1), (1, PICKAXE, 1), (2, AXE, 1), (9, DIRT, 50)]


def shadow_surfaces():
    t = Timeline("shadow_surfaces", "Shadow Candle: one press on each accepted surface (work bench, table, platform), "
                 "then held presses that cannot place (bare floor, air, the work bench itself, one column out of "
                 "reach), a second candle on an occupied candle cell, both facing directions",
                 BASE + [(3, SHADOW, 12)])
    t.tick(3)
    t.tick(1, keys=hotbar(4))
    t.tick(3, at=BENCH[0])
    t.tick(1, keys=L)                      # one-update tap: starts, places in the same update
    t.tick(18)                             # animation and item time run out with the button up
    t.tick(3, keys=L, at=TABLE[1])         # short hold on the table
    t.tick(16)
    t.tick(2, keys=L, at=PLATFORM[0])
    t.tick(16)
    t.tick(22, keys=L, at=GROUND)          # held on bare floor: the animation renews, nothing is placed
    t.tick(4)
    t.tick(17, keys=L, at=AIR)
    t.tick(17, keys=L, at=OCCUPIED)
    t.tick(17, keys=L, at=TABLE_FAR)       # valid table top, one column beyond reach
    t.tick(17, keys=L, at=BENCH[0])        # the cell already holds the first candle
    t.tick(20)
    t.tick(1, keys=["Left"])               # turn to face left (useTurn items turn only when idle)
    t.tick(25)
    t.tick(2, keys=L, at=BENCH[1])         # facing left: work bench right half
    t.tick(16)
    t.tick(2, keys=L, at=TABLE[0])
    t.tick(16)
    t.tick(12, keys=L, at=PLATFORM[1])
    t.tick(1, keys=L + ["Right"])          # turn request while the animation runs
    t.tick(24)
    return t.done()


def water_hold():
    t = Timeline("water_hold", "Water Candle x5: the button stays down while the cursor walks over valid cells; a candle "
                 "goes down whenever the item time is zero, the animation renews while held, the fifth candle "
                 "empties the stack and the slot turns to air when the animation ends; the button stays down after",
                 BASE + [(5, WATER, 5)])
    t.tick(2)
    t.tick(1, keys=hotbar(6))
    t.tick(4, at=BENCH[0])
    t.tick(7, keys=L, at=BENCH[0])
    t.tick(9, keys=L, at=BENCH[1])
    t.tick(11, keys=L, at=TABLE[1])
    t.tick(6, keys=L, at=GROUND)           # nothing to place on: the item time stays zero
    t.tick(3, keys=L, at=TABLE[0])         # placed at once on arrival
    t.tick(14, keys=L, at=PLATFORM[0])
    t.tick(30, keys=L, at=PLATFORM[1])     # the last candle; held past the end of the stack
    t.tick(10)
    return t.done()


def peace_last_scan():
    t = Timeline("peace_last_scan", "Peace Candle x2: both placed (the second is the last of the stack), then the "
                 "hotbar moves to the pickaxe: the placed tiles keep ZonePeaceCandle and Buff 157 through the next "
                 "scene scans; facing left for the second candle",
                 BASE + [(4, PEACE, 2)])
    t.tick(2)
    t.tick(1, keys=hotbar(5))
    t.tick(8, at=PLATFORM[0])
    t.tick(1, keys=L)
    t.tick(20)
    t.tick(1, keys=["Left"])
    t.tick(22, at=TABLE[1])
    t.tick(4, keys=L)                      # last candle, button released before the animation ends
    t.tick(20)
    t.tick(1, keys=hotbar(2))              # pickaxe
    t.tick(40)
    t.tick(1, keys=hotbar(5))              # the emptied slot
    t.tick(12, keys=L)
    t.tick(10)
    return t.done()


def cursor_candle():
    t = Timeline("cursor_candle", "Inventory open, Shadow Candle x2 on the cursor: a press with the cursor item places "
                 "from slot 58; the second press uses the last candle of the cursor stack",
                 BASE + [(3, SHADOW, 2)])
    t.tick(3, inv=True)
    t.tick(1, cursor=[SHADOW, 2], slots=[[3, 0, 0]], at=BENCH[0])
    t.tick(4)
    t.tick(3, keys=L)
    t.tick(18)
    t.tick(3, keys=L, at=BENCH[1])
    t.tick(24)
    t.tick(6, keys=L, at=TABLE[1])
    t.tick(6)
    return t.done()


def cursor_candle_shift3():
    sc = cursor_candle()
    t = Timeline("cursor_candle_shift3", "cursor_candle with three more idle updates first (does the emptied cursor "
                 "stack disappear a fixed number of updates after the placement, or on a GameUpdateCount phase?)",
                 BASE + [(3, SHADOW, 2)])
    t.tick(3, inv=True)
    t.sc["ticks"] += [dict(x) for x in sc["ticks"]]
    return t.done()


def switch_while_held():
    t = Timeline("switch_while_held", "Water Candle held on a valid cell; a hotbar key during the animation buffers the "
                 "change (no renewal, no further candle), a press over an interface gives no target, a held button "
                 "carried over from the shortsword starts the candle at once",
                 BASE + [(5, WATER, 9), (4, PEACE, 9)])
    t.tick(2)
    t.tick(1, keys=hotbar(6))
    t.tick(3, at=BENCH[0])
    t.tick(4, keys=L)
    t.tick(1, keys=L + hotbar(1))          # buffered change to the shortsword while the candle animation runs
    t.tick(30, keys=L, at=BENCH[1])        # the shortsword takes over when animation and item time end
    t.tick(1, keys=L + hotbar(5))          # buffered change to the peace candle during a stab
    t.tick(40, keys=L, at=TABLE[1])        # held through: the peace candle starts without a new press
    t.tick(12)
    t.tick(6, keys=L, ui=True, at=TABLE[0])   # cursor over an interface: no item use
    t.tick(6, at=TABLE[0])
    t.tick(3, keys=L, at=TABLE[0])
    t.tick(18)
    return t.done()


def x_candle_use():
    # The root session's probe scenario (`.lake/client-caller-integration/scenarios.py`), unchanged timeline and
    # inventory, without the arena fixture: the target is out of reach and nothing can be placed.
    t = Timeline("x_candle_use", "client-caller probe x_candle_use re-captured: a fresh press with a cursor Shadow "
                 "Candle starts the 15-update animation; the target is out of reach",
                 [(0, SHORTSWORD, 1), (1, PICKAXE, 1), (2, AXE, 1), (3, SHADOW, 1), (4, PEACE, 2), (5, WATER, 3),
                  (9, DIRT, 50), (12, WOOD, 20), (20, PEACE, 1)], tiles=[])
    t.tick(3, inv=True)
    t.tick(1, keys=L, cursor=[SHADOW, 1], slots=[[3, 0, 0]])
    t.tick(20, keys=L)
    t.tick(5)
    return t.done()


def tap_then_move():
    t = Timeline("tap_then_move", "Peace Candle: one tap places; the cursor then rests on another valid empty cell "
                 "with the button up while the animation is still running and the item time is back to zero "
                 "(nothing may be placed without controlUseItem); a second tap there places",
                 BASE + [(4, PEACE, 4)])
    t.tick(2)
    t.tick(1, keys=hotbar(5))
    t.tick(3, at=BENCH[0])
    t.tick(1, keys=L)
    t.tick(6)
    t.tick(12, at=BENCH[1])                # button up, animation 7..0, item time reaches zero at 4
    t.tick(1, keys=L)
    t.tick(9)
    t.tick(8, at=TABLE[1])                 # again with the table
    t.tick(6)
    return t.done()


def y_pick_candle():
    t = Timeline("y_pick_candle", "PROBE (expected to differ): a placed Shadow Candle is hit with the Copper Pickaxe "
                 "until it breaks; the production session's mining path has no candle tile rule",
                 BASE + [(3, SHADOW, 3)])
    t.tick(2)
    t.tick(1, keys=hotbar(4))
    t.tick(3, at=BENCH[0])
    t.tick(1, keys=L)
    t.tick(20)
    t.tick(1, keys=hotbar(2))              # copper pickaxe
    t.tick(4)
    t.tick(70, keys=L)                     # mine the candle cell
    t.tick(10)
    return t.done()


def y_support_removed():
    t = Timeline("y_support_removed", "PROBE (expected to differ): a Shadow Candle stands on a fixture platform; the "
                 "Copper Pickaxe then removes that platform",
                 BASE + [(3, SHADOW, 3)])
    t.tick(2)
    t.tick(1, keys=hotbar(4))
    t.tick(3, at=PLATFORM[0])
    t.tick(1, keys=L)
    t.tick(20)
    t.tick(1, keys=hotbar(2))
    t.tick(4, at=(PLATFORM[0][0], PLATFORM[0][1] + 1))
    t.tick(70, keys=L)                     # mine the platform under the candle
    t.tick(10)
    return t.done()


def y_right_click():
    t = Timeline("y_right_click", "PROBE (expected to differ): right click on a placed Water Candle "
                 "(Player.TileInteractionsUse toggles frameX 0 <-> 18); the host gets the bestiary placeholder that "
                 "lets LookForTileInteractions run on a dedicated build",
                 BASE + [(5, WATER, 3)])
    t.sc["bestiaryPlaceholder"] = True
    t.tick(2)
    t.tick(1, keys=hotbar(6))
    t.tick(3, at=BENCH[0])
    t.tick(1, keys=L)
    t.tick(20)
    t.tick(1, keys=hotbar(1))
    t.tick(4)
    t.tick(1, keys=["MouseRight"])         # one right click: off
    t.tick(12)
    t.tick(1, keys=["MouseRight"])         # again: on
    t.tick(12)
    t.tick(6, keys=["MouseRight"])         # held: one toggle per press
    t.tick(8)
    return t.done()


def candle_tiles(*cells):
    """Fixture candles as (x, y, tile, frameX); frameX 18 is a candle switched off."""
    return [dict(x=x, y=y, type=t, frameX=fx, frameY=0) for (x, y, t, fx) in cells]


HAMMER = 196


def z_bench_candles():
    t = Timeline("z_bench_candles", "Root, candle breaking: fixture Shadow and Peace Candles stand on the two cells of "
                 "the work bench; the Copper Pickaxe breaks the left bench cell (both candles fall inside the bench's "
                 "cell kills, before the bench item)",
                 BASE, tiles=ARENA_TILES + candle_tiles((3243, 564, 646, 0), (3244, 564, 372, 0)))
    t.tick(2)
    t.tick(1, keys=hotbar(2))
    t.tick(4, at=(3243, 565))
    t.tick(50, keys=L)
    t.tick(45)
    return t.done()


def z_off_and_neighbour():
    t = Timeline("z_off_and_neighbour", "Root, candle breaking: a switched-off Water Candle and a Peace Candle on the two "
                 "fixture platforms, a switched-off Shadow Candle on the bench. The pickaxe removes the platform under "
                 "the Water Candle (the Peace Candle on the neighbour stays), then breaks the Peace Candle, then the "
                 "switched-off Shadow Candle",
                 BASE, tiles=ARENA_TILES + candle_tiles((3249, 563, 49, 18), (3250, 563, 372, 0), (3244, 564, 646, 18)))
    t.tick(2)
    t.tick(1, keys=hotbar(2))
    t.tick(4, at=(3249, 564))
    t.tick(40, keys=L)
    t.tick(30, at=(3250, 563))
    t.tick(40, keys=L)
    t.tick(30, at=(3244, 564))
    t.tick(40, keys=L)
    t.tick(40)
    return t.done()


def z_hammer_platform():
    t = Timeline("z_hammer_platform", "Root, candle breaking: Shadow and Water Candles on the two fixture platforms; "
                 "the Wooden Hammer pounds the left platform through its whole cycle, then the right one",
                 BASE + [(4, HAMMER, 1)], tiles=ARENA_TILES + candle_tiles((3249, 563, 646, 0), (3250, 563, 49, 0)))
    t.tick(2)
    t.tick(1, keys=hotbar(5))
    t.tick(4, at=(3249, 564))
    for _ in range(5):
        t.tick(1, keys=L)
        t.tick(42)
    t.tick(4, at=(3250, 564))
    for _ in range(5):
        t.tick(1, keys=L)
        t.tick(42)
    return t.done()


ALL = dict(z_bench_candles=z_bench_candles, z_off_and_neighbour=z_off_and_neighbour, z_hammer_platform=z_hammer_platform, tap_then_move=tap_then_move, y_pick_candle=y_pick_candle, y_support_removed=y_support_removed, y_right_click=y_right_click, shadow_surfaces=shadow_surfaces, water_hold=water_hold, peace_last_scan=peace_last_scan,
           cursor_candle=cursor_candle, cursor_candle_shift3=cursor_candle_shift3, switch_while_held=switch_while_held, x_candle_use=x_candle_use)


def client_pick(id,name):
    t=Timeline("client_pick_"+name,"Declared pre-placed candle, continuous real client pick and dust lifetime",BASE,tiles=ARENA_TILES+candle_tiles((3243,564,id,0)))
    t.tick(2).tick(1,keys=hotbar(2)).tick(4,at=BENCH[0]).tick(65,keys=L).tick(80)
    return t.done()
def client_support():
    t=Timeline("client_support_shadow","Declared Shadow Candle on wooden platform; remove its support",BASE,tiles=ARENA_TILES+candle_tiles((3249,563,646,0)))
    t.tick(2).tick(1,keys=hotbar(2)).tick(4,at=(3249,564)).tick(65,keys=L).tick(80)
    return t.done()
def client_bench():
    t=Timeline("client_bench_pair","Declared water and peace candles on both workbench cells; direct left-cell mining nests both kills",BASE,tiles=ARENA_TILES+candle_tiles((3243,564,49,0),(3244,564,372,0)))
    t.tick(2).tick(1,keys=hotbar(2)).tick(4,at=(3243,565)).tick(65,keys=L).tick(80)
    return t.done()
def client_hammer():
    t=Timeline("client_hammer_pair","Declared shadow and water candles on two wooden platforms; one real hammer action",BASE+[(4,HAMMER,1)],tiles=ARENA_TILES+candle_tiles((3249,563,646,0),(3250,563,49,0)))
    t.tick(2).tick(1,keys=hotbar(5)).tick(4,at=(3249,564)).tick(1,keys=L).tick(144)
    return t.done()
def client_hammer_nested():
    t=Timeline("client_hammer_nested","Declared shadow/water candles on paired platforms; three real tap/release hammer shape changes remove the shadow support",BASE+[(4,HAMMER,1)],tiles=ARENA_TILES+candle_tiles((3249,563,646,0),(3250,563,49,0)))
    t.tick(2).tick(1,keys=hotbar(5)).tick(4,at=(3249,564))
    for _ in range(3):t.tick(1,keys=L).tick(42)
    t.tick(80)
    return t.done()
ALL.update(client_pick_water=lambda:client_pick(49,"water"),client_pick_peace=lambda:client_pick(372,"peace"),client_pick_shadow=lambda:client_pick(646,"shadow"),client_support_shadow=client_support,client_bench_pair=client_bench,client_hammer_pair=client_hammer,client_hammer_nested=client_hammer_nested)


def client_snow_ice(tile, label):
    t = Timeline("client_pick_" + label, "Declared snow/ice tile; complete Player.PickTile, failed/successful KillTile prefixes, physical drop/pickup, dust update and lighting", BASE,
                 tiles=ARENA_TILES + [dict(x=3243,y=564,type=tile,frameX=0,frameY=0)])
    t.tick(2).tick(1,keys=hotbar(2)).tick(4,at=BENCH[0]).tick(75,keys=L).tick(80)
    return t.done()
ALL.update(client_pick_snow=lambda:client_snow_ice(147,"snow"),client_pick_ice=lambda:client_snow_ice(161,"ice"))


def snow_ice_matrix():
    t=Timeline("snow_ice_matrix","Declared exhaustive same-material/air eight-neighbor masks and three existing frame-number variants; complete TileFrame with no reset",BASE)
    t.tick(1)
    sc=t.done();sc["framingMatrix"]=True
    return sc
ALL["snow_ice_matrix"]=snow_ice_matrix


def pickup_texts(busy):
    t=Timeline("pickup_shared_text_"+str(busy),"Full real Player.Update picks heart then mana star into one shared100-slot CombatText pool; full world FloatingText advances once; declared initial occupied slots",BASE)
    t.tick(12)
    sc=t.done();sc["textFixture"]=dict(life=50,mana=0,busy=busy,busyLife=3,noPooling=False,items=[[0,58,1],[1,184,1]])
    return sc
ALL.update({"pickup_text_"+str(busy):(lambda busy=busy:pickup_texts(busy)) for busy in [0,99,100]})


def npc_texts(busy):
    t=Timeline("npc_shared_text_"+str(busy),"Complete original world/NPC update, boundMechanic123 vsAngryBones31 with real255 immunity countdown, shared100 text lifetime and five scoped RNGs",BASE)
    t.tick(72)
    sc=t.done();sc["textFixture"]=dict(life=100,mana=20,busy=busy,busyLife=3,noPooling=False,items=[],actors=[[0,123,3243*16+8,566*16],[1,31,3243*16+14,566*16]])
    return sc
ALL.update({"npc_text_"+str(busy):(lambda busy=busy:npc_texts(busy)) for busy in [0,99,100]})


def pickup_font_error():
    t=Timeline("pickup_font_error","Expected complete original Player.Update to stop inside first HealEffect; later world phases must not execute and later heart/star slots stay untouched",BASE)
    t.tick(1,draws=0)
    sc=t.done();sc["textFixture"]=dict(life=95,mana=0,busy=99,busyLife=3,noPooling=False,items=[[0,58,1],[1,184,1],[2,58,1]],missingFonts=True,expectedPlayerError=True)
    return sc
ALL["pickup_font_error"]=pickup_font_error


# ---- equipment supplement (Claude, 2026-11-19): whole Player.Update with worn equipment ----
GOLD = [[0, 92, 0], [1, 83, 0], [2, 79, 0]]
BONES = 31


ACTORS = [[0, 123, 3243 * 16 + 8, 566 * 16], [1, 31, 3243 * 16 + 14, 566 * 16]]


def equip(name, description, ticks, armor, life=100, lifeMax=100, mana=0, manaMax=20, immune=1_000_000, actors=ACTORS, extra=False, regenCount=None):
    # statLifeMax stays below 120: above it the Lean world clock stops at its unported weather boundary
    t = Timeline(name, description, BASE)
    ticks(t)
    sc = t.done()
    sc["textFixture"] = dict(life=life, mana=mana, busy=0, busyLife=3, noPooling=False, items=[], lifeMax=lifeMax, manaMax=manaMax,
                             immuneTime=immune, armor=[list(a) for a in armor], extraAccessory=extra, actors=[list(a) for a in actors])
    if regenCount is not None:
        sc["textFixture"]["lifeRegenCount"] = regenCount
    return sc


# ---- hurt supplement (Claude, 2026-11-19): Player.Hurt with its real sound, blood and death branch ----
def f32bits(x):
    return struct.unpack("<I", struct.pack("<f", x))[0]


LAVA_PIT = (
    [dict(x=x, y=566, type=BRICK) for x in range(3238, 3245)]
    + [dict(x=3244, y=y, type=BRICK) for y in range(558, 566)]          # tall walls: nothing walks or jumps in
    + [dict(x=3248, y=y, type=BRICK) for y in range(558, 566)]
    + [dict(x=x, y=y, liquid=255, liquidType=1) for x in (3245, 3246, 3247) for y in (564, 565)]
)


# With audio on, the Angry Bones striking the bound Mechanic plays NPCHit with a pitch draw from the
# UpdateNPCs stream that the Lean NPC phase does not model yet (superseded-mechanic-strike-audio/).
# The hurt timelines therefore keep only the Angry Bones.
BONES_ONLY = [[0, 31, 3243 * 16 + 14, 566 * 16]]
# Bones just left of the player's centre: the first hit (update 1) knocks the player to the right. Knocked
# to the left the player lands on the work bench and the natural spawn of update 38 reaches an unported
# branch before the second hit (superseded-spawner-boundary-38/).
BONES_ON_PLAYER = [[0, 31, 3246 * 16 - 2, 566 * 16]]


def hurt(name, description, ticks=45, armor=(), life=100, voice=1, pitch=0.0, immune=0, lava=False, lavaTime=None, actors=BONES_ONLY, lethal=False, air=None, fallStart=None, prefill=False, fallSpeed=None):
    t = Timeline(name, description, BASE, tiles=LAVA_PIT if lava else ARENA_TILES)
    t.tick(ticks)
    sc = t.done()
    sc["textFixture"] = dict(life=life, mana=0, busy=0, busyLife=3, noPooling=False, items=[], lifeMax=100, manaMax=20,
                             immuneTime=immune, armor=[list(a) for a in armor], extraAccessory=False,
                             actors=[list(a) for a in actors], voiceVariant=voice, voicePitchOffsetBits=f32bits(pitch),
                             soundStyleSeed=20261119)
    if lava:
        sc["textFixture"].update(inLava=True, wetCount=0)
    if prefill:
        sc["textFixture"].update(prefillMaleSlots=True)
    if air is not None:
        sc["textFixture"].update(airTiles=air)
    if fallStart is not None:
        sc["textFixture"].update(fallStart=fallStart)
    if fallSpeed is not None:
        sc["textFixture"].update(fallSpeedBits=f32bits(fallSpeed))
    if lethal:
        # the death message needs a language; the replay compares the lethal update up to the Hurt sound point only
        sc["textFixture"].update(english=True, lethalScope="hurtSoundPoint")
    if lavaTime is not None:
        sc["textFixture"]["lavaTime"] = lavaTime
    return sc


ALL.update(dict(
    hurt_contact_male=lambda: hurt("hurt_contact_male", "Angry Bones touches a male-voiced player: PlayHurtSound type 1 with one Main.rand.Next(3) before the blood loop"),
    hurt_contact_female=lambda: hurt("hurt_contact_female", "Female voice with voicePitchOffset 0.5: type 20, remapped pitch", voice=2, pitch=0.5),
    hurt_contact_default=lambda: hurt("hurt_contact_default", "Default voice 3 with voicePitchOffset -0.25: type 42 style 317, pitch variance from the declared SoundStyle stream", voice=3, pitch=-0.25),
    hurt_contact_silent=lambda: hurt("hurt_contact_silent", "Voice 4: no sound request at all", voice=4),
    hurt_contact_shield=lambda: hurt("hurt_contact_shield", "Cobalt Shield: noKnockback, velocity and fallStart untouched by the hit", armor=[[3, 156, 0]]),
    hurt_contact_lethal=lambda: hurt("hurt_contact_lethal", "Life 5 against 22 damage: negative life at the sound request, then the death branch", life=5, ticks=30, lethal=True),
    # 72 updates reach the unported natural spawn at update 46 (superseded-spawner-boundary/): the
    # Angry Bones starts on the player instead, so both hits fall inside 45 updates.
    hurt_contact_twice=lambda: hurt("hurt_contact_twice", "Two hits 40 immunity frames apart, male voice", ticks=72, actors=BONES_ON_PLAYER),
    hurt_contact_default_twice=lambda: hurt("hurt_contact_default_twice", "Two hits with the default voice: two pitch samples from the declared SoundStyle stream", voice=3, ticks=72, actors=BONES_ON_PLAYER),
    # No actor here: an Angry Bones walks into the pit and the lava strikes it (superseded-npc-in-lava/).
    # 30 updates: the second lava hit at update 41 would kill (lethal-killme-language-null/).
    # Root, 2026-11-19: the original two-NPC fixture stays. The Angry Bones strikes the bound Mechanic at
    # update 1 (NPCHit1 with a pitch draw from UpdateNPCs when audible).
    hurt2_contact_male=lambda: hurt("hurt2_contact_male", "The original two-NPC fixture with audio on: NPCHit1 of the struck Mechanic in the NPC phase, then the player's hurt", actors=ACTORS),
    hurt2_contact_default=lambda: hurt("hurt2_contact_default", "The same with the default voice", voice=3, pitch=-0.25, actors=ACTORS),
    hurt2_contact_twice=lambda: hurt("hurt2_contact_twice", "The original two-NPC fixture for 72 updates: two player hurts 40 frames apart", ticks=72, actors=ACTORS),
    # Fall: the player starts 4 tiles above the floor with a declared fallStart 28 tiles higher still,
    # lands, and the next update's fall block finds 32 tiles: (32 - 25) * 10 = 70 damage.
    hurt_fall=lambda: hurt("hurt_fall", "A landing after 32 tiles: fall Hurt (no knockback) with sound and blood, fallStart reset", ticks=45, immune=1_000_000, actors=[], air=4, fallStart=559 - 28),
    hurt_fall_horseshoe=lambda: hurt("hurt_fall_horseshoe", "The same landing with a Lucky Horseshoe: noFallDmg, no Hurt", ticks=45, immune=1_000_000, actors=[], air=4, fallStart=559 - 28, armor=[[3, 158, 0]]),
    hurt_fall_short=lambda: hurt("hurt_fall_short", "A landing after 24 tiles: under the limit of 25, no Hurt", ticks=45, immune=1_000_000, actors=[], air=4, fallStart=559 - 20),
    # A player at rest in the air is "landed" for the fall block of update 1 (velocity.Y == 0): the three
    # scenarios above are hit there, before the first UpdateEquips. These start already falling (declared
    # velocity.Y 1), so the block first acts on the real landing, with the equipment flags of an update.
    hurt_fall_landing=lambda: hurt("hurt_fall_landing", "Already falling: lands after 32 tiles, (32 - 25) * 10 = 70 damage at the landing", ticks=45, immune=1_000_000, actors=[], air=4, fallStart=559 - 28, fallSpeed=1.0),
    hurt_fall_landing_horseshoe=lambda: hurt("hurt_fall_landing_horseshoe", "The same landing with a Lucky Horseshoe: no Hurt", ticks=45, immune=1_000_000, actors=[], air=4, fallStart=559 - 28, fallSpeed=1.0, armor=[[3, 158, 0]]),
    hurt_fall_landing_limit=lambda: hurt("hurt_fall_landing_limit", "A landing after exactly 25 tiles: no Hurt", ticks=45, immune=1_000_000, actors=[], air=4, fallStart=559 - 21, fallSpeed=1.0),
    hurt_fall_landing_over=lambda: hurt("hurt_fall_landing_over", "A landing after 26 tiles: 10 damage", ticks=45, immune=1_000_000, actors=[], air=4, fallStart=559 - 22, fallSpeed=1.0),
    hurt_contact_slots=lambda: hurt("hurt_contact_slots", "Male voice with all three hit slots already holding an instance: the hit stops the old instance of its variation", prefill=True),
    hurt_lava=lambda: hurt("hurt_lava", "Standing in lava: Hurt(ByOther(2), 80) with sound and blood, no knockback, On Fire!", ticks=30, immune=1_000_000, lava=True, actors=[]),
    hurt_lava_helmet=lambda: hurt("hurt_lava_helmet", "Wood Helmet (defense 1): 79.5 truncated to 79 for text, life and blood count", ticks=30, immune=1_000_000, lava=True, life=100, armor=[[0, 727, 0]], actors=[]),
    hurt_lava_lethal=lambda: hurt("hurt_lava_lethal", "Life 30 in lava: -50 at the sound, death by lava", ticks=10, immune=1_000_000, lava=True, life=30, actors=[], lethal=True),
))


# ---- death supplement (Claude, 2026-11-19): the local player's KillMe, the gravestone and UpdateDead ----
COINS = [(50, 71, 80), (51, 72, 30), (52, 73, 2)]          # 80 copper, 30 silver, 2 gold in the coin slots


def death(name, description, ticks=90, life=5, voice=1, lava=False, actors=BONES_ONLY, coins=(), budget=None, air=None, fallStart=None, fallSpeed=None, armor=()):
    sc = hurt(name, description, ticks=ticks, life=life, voice=voice, lava=lava, actors=actors, air=air, fallStart=fallStart,
              fallSpeed=fallSpeed, armor=armor, immune=1_000_000 if (lava or air is not None) else 0)
    sc["inventory"] = [list(x) for x in BASE] + [list(c) for c in coins]
    sc["textFixture"].update(english=True)
    if budget is not None:
        sc["textFixture"].update(maxDustToDraw=budget)
    return sc


def respawn_equipped():
    # the same unbroken loop wearing a Wood set (defense 4 with the set bonus), a Band of Regeneration and a
    # Cobalt Shield: the stats after Player.Spawn come from the first UpdateEquips of the new life
    sc = respawn_loop()
    sc["name"] = "death_respawn_equipped"
    sc["description"] = "The respawn loop with a Wood set, a Band of Regeneration and a Cobalt Shield; life 3 so the hit is still lethal"
    sc["textFixture"].update(life=3, armor=[[0, 727, 0], [1, 728, 0], [2, 729, 0], [3, 49, 0], [4, 156, 0]])
    return sc


def death_swing():
    # the left button is held from the start: a sword swing is under way when the hit kills, and stays held
    sc = death("death_contact_swing", "Left button held throughout with the Copper Shortsword: death in the middle of item use, ItemCheck of the death update, UpdateDead afterwards", ticks=90)
    # the first capture held the button from update 1 and no use ever started (releaseUseItem needs one
    # update with the button up): superseded-swing-never-started/
    for tick in sc["ticks"][2:]:
        tick["keys"] = ["MouseLeft"]
    return sc


def style_melee(name, description, ticks, actors, immune=1_000_000):
    # shared SoundStyle stream: item use sounds and the NPCHit / NPCDeath of strikes by the player
    sc = hurt(name, description, ticks=ticks, actors=actors, immune=immune)
    for tick in sc["ticks"][2:]:
        tick["keys"] = ["MouseLeft"]
    return sc


def luck_surface(name, description, item, ticks=72, armor=(), tile=(2102, 307), extra=(), keys=None):
    # at the world's spawn on the surface: TryRecalculatingTorchLuck calculates every update from the
    # held torch alone (the remembered centre is above the surface), outside the dungeon zone
    # a closed dirt box (floor three rows thick, walls and a ceiling): the world has water around the spawn,
    # and the session settles liquids after the fixture while the original settled them before it
    # (superseded-luck-liquid-below-floor/, superseded-luck-open-box/)
    shell = [dict(x=x, y=y, type=0) for x in range(tile[0] - 9, tile[0] + 10) for y in range(tile[1] - 7, tile[1] + 3)
             if not (tile[0] - 8 <= x <= tile[0] + 8 and tile[1] - 6 <= y < tile[1])]
    floor = shell
    air = [dict(x=x, y=y, type=None, liquid=0) for x in range(tile[0] - 8, tile[0] + 9) for y in range(tile[1] - 6, tile[1])]
    sc = hurt(name, description, ticks=ticks, actors=[], immune=1_000_000, armor=armor)
    sc["playerTile"] = list(tile)
    sc["tiles"] = floor + air + [dict(t) for t in extra]
    if keys is not None:
        for index, t in enumerate(sc["ticks"], 1):
            t["keys"] = keys(index)
    sc["region"] = [tile[0] - 8, tile[1] - 6, tile[0] + 8, tile[1] + 2]
    camera = camera_for(tile)
    for t in sc["ticks"]:
        t["camera"] = list(camera)
    sc["inventory"] = [[0, item, 10]] + [list(x) for x in BASE[1:]]
    return sc


def respawn_loop():
    # Root, 2026-11-19: one unbroken run from the lethal hit through the whole natural countdown (600 updates of
    # UpdateDead), the original Player.Spawn, and ordinary movement afterwards. Nothing is shortened.
    sc = death("death_respawn", "Life 5, contact death at update 23, 600 updates dead, Player.Spawn at update 623, then standing, "
               "walking right, a jump and walking left until update 720", ticks=720)
    for index, tick in enumerate(sc["ticks"], 1):
        if 640 <= index < 665:
            tick["keys"] = ["Right"]
        elif 670 <= index < 676:
            tick["keys"] = ["Jump"]
        elif 690 <= index < 712:
            tick["keys"] = ["Left"]
    return sc


ALL.update(dict(
    death_contact=lambda: death("death_contact", "Life 5, Angry Bones contact: Hurt to the sound, KillMe (death sound, corpse, 100 dust in an empty visible pool, text), gravestone, UpdateDead"),
    death_contact_crowded=lambda: death("death_contact_crowded", "The same with maxDustToDraw 120: the burst crosses the 70 / 80 / 90 % refusal thresholds of the shared pool", budget=120),
    death_contact_coins=lambda: death("death_contact_coins", "The same carrying 80 copper, 30 silver and 2 gold: DropCoins and the coin value given to the gravestone", coins=COINS),
    death_contact_female=lambda: death("death_contact_female", "Female voice", voice=2),
    death_lava=lambda: death("death_lava", "Life 30 standing in lava, no NPC: lava death text, hitDirection 0, the gravestone cannot stand in the lava", life=30, lava=True, actors=[]),
    style_swing_air=lambda: style_melee("style_swing_air", "Copper Shortsword swings in the air, no NPC: Item1 use sound through PlaySound(LegacySoundStyle)", 36, []),
    style_melee_bones=lambda: style_melee("style_melee_bones", "An immune player stabbing the Angry Bones standing on them: use sounds, NPCHit of each strike, the death if it comes", 72, BONES_ON_PLAYER),
    npc_drops_slimes=lambda: (lambda sc: (sc["textFixture"].update(npcDropIds=[1, -3, -4, -5, -6, -7, -8, -9, -10]), sc)[1])(hurt("npc_drops_slimes", "One update; the fixture event carries the drop rules of the slime ids", ticks=1, actors=[], immune=1_000_000)),
    npc_defaults_survey=lambda: (lambda sc: (sc["textFixture"].update(npcDefaultsSurvey=True), sc)[1])(hurt("npc_defaults_survey", "One update; the fixture event carries the SetDefaults fields of every NPC id", ticks=1, actors=[], immune=1_000_000)),
    npc_sound_survey=lambda: (lambda sc: (sc["textFixture"].update(npcSoundSurvey=True), sc)[1])(hurt("npc_sound_survey", "One update; the fixture event carries HitSound / DeathSound of every NPC type from the game's own SetDefaults", ticks=1, actors=[], immune=1_000_000)),
    # review check 1: an Ice Torch held in a surface snow zone (a declared slab of 1,586 snow blocks
    # under the box; SnowTileNormalThreshold 1500): torch luck +1
    luck_snow_ice_torch=lambda: luck_surface("luck_snow_ice_torch", "Holding an Ice Torch in a declared surface snow zone: torch luck 1, luck 0.2", 974,
        extra=[dict(x=x, y=y, type=147) for x in range(2102 - 30, 2102 + 31) for y in range(307 + 3, 307 + 29)]),
    # review check 2: below the surface (tile 2400, 380; surface 323; 1500 is jungle: spawner-biome-boundary/) the scan runs one row per update around the
    # centre remembered at update 1; the player walks right from update 20 to 45; the only scoring torch (Bone, style
    # 13) sits at the remembered rectangle's last row / last column (1540, 418): luck changes on the counter-80 call
    luck_cave_scan=lambda: luck_surface("luck_cave_scan", "Underground torch scan with the player moving away mid-scan; one Bone Torch at the last corner (2440, 418)", 3507,
        ticks=100, tile=(2400, 380), extra=[dict(x=2440, y=418, type=4, frameX=0, frameY=13 * 22)],
        keys=lambda i: ["Right"] if 20 <= i < 45 else []),
    luck_bone_torch=lambda: luck_surface("luck_bone_torch", "Holding a Bone Torch on the surface outside any biome: torch luck 0.5, luck 0.1 for the spawner", 3004),
    luck_ice_torch=lambda: luck_surface("luck_ice_torch", "Holding an Ice Torch outside the snow: a bad torch, torch luck clamped to 0", 974),
    luck_bone_torch_horseshoe=lambda: luck_surface("luck_bone_torch_horseshoe", "Bone Torch and a Lucky Horseshoe: 0.1 + 0.05", 3004, armor=[[3, 158, 0]]),
    death_respawn=lambda: respawn_loop(),
    death_respawn_equipped=lambda: respawn_equipped(),
    death_contact_swing=lambda: death_swing(),
    death_lava_coins=lambda: death("death_lava_coins", "Lava death carrying coins: the coins drop into the lava", life=30, lava=True, actors=[], coins=COINS),
    death_fall=lambda: death("death_fall", "Already falling, lands after 60 tiles with life 100: 350 damage, death by falling", life=100, actors=[], air=4, fallStart=559 - 56, fallSpeed=1.0),
))


def stand(n):
    return lambda t: t.tick(n)


def run_back_and_forth(t):
    t.tick(2)
    for keys_, n in ((["Right"], 14), (["Left"], 22), (["Right"], 18), ((), 8), (["Left"], 8)):
        t.tick(n, keys=keys_)


def jumps(t):
    t.tick(3)
    t.tick(4, keys=["Jump"])
    t.tick(44)
    t.tick(1, keys=["Jump"])
    t.tick(20)


px, py = PLAYER_TILE[0] * 16 - 2, PLAYER_TILE[1] * 16
ALL.update(
    equip_contact_gold=lambda: equip("equip_contact_gold", "Angry Bones touching a player in a full Gold set with a Warding Shackle: contact damage with real statDefense, immunity frames, several hits",
                                     stand(45), GOLD + [[3, 216, 65]], immune=0),
    equip_contact_bare=lambda: equip("equip_contact_bare", "The same contact without equipment (defense 0)", stand(45), [], immune=0),
    equip_contact_wood=lambda: equip("equip_contact_wood", "Wood set (defense 1+1+0, set +1) and Copper helmet swapped in is not done; plain Wood contact", stand(45),
                                     [[0, 727, 0], [1, 728, 0], [2, 729, 0]], immune=0),
    equip_run_hermes=lambda: equip("equip_run_hermes", "Hermes Boots, Quick Aglet and Anklet of the Wind: runAcceleration and maxRunSpeed times moveSpeed, accRunSpeed 6",
                                   run_back_and_forth, [[3, 54, 0], [4, 285, 76], [5, 212, 0]]),
    equip_sprint_hermes=lambda: equip("equip_sprint_hermes", "One long run to the left in Hermes Boots with a Quick Aglet and an Anklet: past maxRunSpeed 3.57 into the accRunSpeed band, then braking",
                                      lambda t: (t.tick(2), t.tick(48, keys=["Left"]), t.tick(8), t.tick(14, keys=["Right"])), [[3, 54, 0], [4, 285, 76], [5, 212, 0]]),
    equip_sprint_bare=lambda: equip("equip_sprint_bare", "The same long run without equipment (stops accelerating at 3)",
                                    lambda t: (t.tick(2), t.tick(48, keys=["Left"]), t.tick(8), t.tick(14, keys=["Right"])), []),
    equip_run_bare=lambda: equip("equip_run_bare", "The same inputs without equipment", run_back_and_forth, []),
    equip_run_aglet=lambda: equip("equip_run_aglet", "Aglet only: maxRunSpeed 3.15 without the fast band of the boots", run_back_and_forth, [[3, 285, 0]]),
    equip_regen_bands=lambda: equip("equip_regen_bands", "Band of Regeneration and an Arcane Band of Starpower on a hurt player with little mana: lifeRegen +2, statManaMax2 100 + 40 + 20",
                                    stand(72), [[3, 49, 0], [4, 111, 66]], life=40, lifeMax=100, mana=3, manaMax=100, regenCount=100),
    equip_regen_bare=lambda: equip("equip_regen_bare", "The same player without equipment", stand(72), [], life=40, lifeMax=100, mana=3, manaMax=100, regenCount=100),
    equip_mana_cap=lambda: equip("equip_mana_cap", "statManaMax2 clamp: base 400 with two Bands of Starpower stays 400", stand(72), [[3, 111, 0], [4, 111, 66]], mana=380, manaMax=400),
    equip_jump_balloon=lambda: equip("equip_jump_balloon", "Shiny Red Balloon: jumpHeight 20 and jumpSpeed 6.51", lambda t: (t.tick(3), t.tick(4, keys=["Jump"]), t.tick(30)), [[3, 159, 0]]),
    equip_jump_bare=lambda: equip("equip_jump_bare", "The same jumps without equipment", jumps, []),
    equip_slots_classic=lambda: equip("equip_slots_classic", "Classic world: accessories in the Demon Heart and Master slots give nothing; armor of the wrong kind gives nothing",
                                      stand(45), [[0, 79, 0], [8, 212, 0], [9, 49, 0], [3, 216, 62]], immune=0, extra=True))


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
    w, h = sc["screen"]
    s.setf("Main", "screenWidth", "i32", w)
    s.setf("Main", "screenHeight", "i32", h)
    s.setf("Main", "mapEnabled", "bool", True)
    s.setf("Main", "screenPosition", "vec2", tuple(map(float, sc["ticks"][0]["camera"])))
    scan(s, "fixture")
    player_reg(s)
    s.callm2("fixtureBiomes", "reg", "UpdateBiomes", [])
    s.callm2("clientInit","static","ProbeClientInit",[("str",str(world.parent/"client-events.ndjson")),("str",str(world.parent/"textures.json")),("bool",sc["nativeClient"]["audioSupported"]),("bool",sc["nativeClient"]["dedServ"])],static_type="Terraria.Main")
    if sc.get("textFixture"):
        s.callm2("textFixture","static","ProbeClientTextFixture",[("str",json.dumps(sc["textFixture"])),("str",str(world.parent/"combat-fonts.json"))],static_type="Terraria.Main")
        scan(s,"textFixture.scene")
        player_reg(s);s.callm2("textFixture.biomes","reg","UpdateBiomes",[])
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
    for stream in STREAMS + ("UpdateProjectiles",):
        s.swap(stream)
        rng(s, f"start.{stream}.")
    for index, tick in enumerate(sc["ticks"], 1):
        k = str(index)
        s.callstatic("Terraria.Main","MouseOversClear")
        keys(s, set(tick["keys"]))
        sets(s, "Terraria.GameInput.PlayerInput", "ScrollWheelDelta", "i32", tick["scrollWheelDelta"])
        s.setf("Main", "screenPosition", "vec2", tuple(map(float, tick["camera"])))
        s.setf("Main", "mouseX", "i32", tick["mouse"][0])
        s.setf("Main", "mouseY", "i32", tick["mouse"][1])
        s.setf("player", "mouseInterface", "bool", tick["mouseInterface"])
        s.setf("Main", "playerInventory", "bool", tick["inventoryOpen"])
        s.setf("Main", "mouseRight", "bool", tick.get("mouseRight", False))
        s.setf("Main", "mouseRightRelease", "bool", tick.get("mouseRightRelease", False))
        if tick["changeItem"] is not None:
            s.setf("player", "changeItem", "i32", tick["changeItem"])
        for slot, item, stack in tick["slots"]:
            s.setinv(slot, item, stack)
        if tick["cursor"] is not None:
            s.setmouse(*tick["cursor"])
        s.callstatic("Terraria.NPC", "UpdateProtectedSpawnSlots")
        s.callstatic("Terraria.Main","ProbeClientAdvanceClock")
        if sc.get("textFixture",{}).get("fixtureWeather"):
            # outer-weather supplement: DoUpdate's weather block precedes DoUpdateInWorld (il/Main.DoUpdate.il IL_0959..IL_0aab)
            s.callm2("phase-weather"+k,"static","ProbeClientStage",[("i32",index),("str","weather")],static_type="Terraria.Main")
            s.callm2("weather"+k,"static","ProbeClientWeatherSection",[],static_type="Terraria.Main")
        s.swap("UpdatePlayers")
        s.callm2("clientBefore"+k,"static","ProbeClientPhase",[("i32",index),("str","beforePlayer")],static_type="Terraria.Main")
        if sc.get("textFixture",{}).get("expectedPlayerError"):
            s.callm2("tryPlayer"+k,"static","ProbeClientTryPlayerUpdate",[("i32",WHO)],static_type="Terraria.Main")
        else:s.calli("Update", WHO)
        s.callm2("clientAfter"+k,"static","ProbeClientPhase",[("i32",index),("str","afterPlayer")],static_type="Terraria.Main")
        rng(s, k + ".UpdatePlayers.")
        player(s, k)
        counters(s, k)
        s.dump2(k + ".tiles", *region)
        if sc.get("textFixture",{}).get("expectedPlayerError"):
            for stream in ["SpawnNPC","UpdateNPCs","UpdateDust","UpdateTime"]:
                s.swap(stream);rng(s,k+"."+stream+".")
            for i in range(SLOTS):
                for name,kind in SLOT_FIELDS.items():
                    npc_reg(s,i);regf(s,name);regval(s,f"{k}.n{i}.{name}",kind)
            s.items(k+".items")
        else:
            s.swap("SpawnNPCs")
            s.callm2("phase-spawn"+k,"static","ProbeClientStage",[("i32",index),("str","spawn")],static_type="Terraria.Main")
            s.callm("spawn", "maininst", "UpdateWorld_SpawnNPCs", [])
            s.swap("SpawnNPC")
            rng(s, k + ".SpawnNPC.")
            s.swap("UpdateNPCs")
            s.callm2("phase-npc"+k,"static","ProbeClientStage",[("i32",index),("str","npc")],static_type="Terraria.Main")
            s.callm("npc", "maininst", "UpdateWorld_NPCs", [])
            rng(s, k + ".UpdateNPCs.")
            for i in range(SLOTS):
                for name, kind in SLOT_FIELDS.items():
                    npc_reg(s, i); regf(s, name); regval(s, f"{k}.n{i}.{name}", kind)
            s.swap("UpdateGores")
            s.callm2("phase-gore"+k,"static","ProbeClientStage",[("i32",index),("str","gore")],static_type="Terraria.Main")
            s.callm("gores", "maininst", "UpdateWorld_Gores", [])
            s.swap("UpdateProjectiles")
            s.callm2("phase-projectile"+k,"static","ProbeClientStage",[("i32",index),("str","projectile")],static_type="Terraria.Main")
            s.callm("projectiles", "maininst", "UpdateWorld_Projectiles", [])
            # death supplement: the projectile stage's own stream and a snapshot (with projectiles) after it
            rng(s, k + ".UpdateProjectiles.")
            s.callm2("afterProjectile"+k,"static","ProbeClientPhase",[("i32",index),("str","afterProjectile")],static_type="Terraria.Main")
            s.swap("UpdateItems")
            s.callm2("phase-items"+k,"static","ProbeClientStage",[("i32",index),("str","items")],static_type="Terraria.Main")
            s.callm("worldItems", "maininst", "UpdateWorld_Items", [])
            s.items(k + ".items")
            s.swap("UpdateDust")
            s.callm2("beforeDust"+k,"static","ProbeClientPhase",[("i32",index),("str","beforeDust")],static_type="Terraria.Main")
            s.callm("dust", "maininst", "UpdateWorld_Dust", [])
            s.callm2("afterDust"+k,"static","ProbeClientPhase",[("i32",index),("str","afterDust")],static_type="Terraria.Main")
            rng(s,k+".UpdateDust.")
            if sc.get("textFixture"):
                s.swap("UpdateFloatingText")
                s.callm("floatingText", "maininst", "UpdateWorld_FloatingText", [])
                s.callm2("floatingText"+k,"static","ProbeClientPhase",[("i32",index),("str","afterFloatingText")],static_type="Terraria.Main")
            s.swap("UpdateTime")
            s.callm2("phase-time"+k,"static","ProbeClientStage",[("i32",index),("str","time")],static_type="Terraria.Main")
            s.callm("time", "maininst", "UpdateWorld_Time", [])
            rng(s, k + ".UpdateTime.")
            # death supplement: the region again after every world stage (the first dump is right after Player.Update)
            s.dump2(k + ".tilesEnd", *region)
        for d in range(tick["draws"]):
            s.setf("Main", "screenPosition", "vec2", tuple(map(float, tick["camera"])))
            s.callm2("phase-draw"+k,"static","ProbeClientStage",[("i32",index),("str","drawLighting")],static_type="Terraria.Main")
            s.callm("draw", "maininst", "ProbeDrawLighting", [])
            lighting(s, f"{k}.draw{d}")
            if sc.get("drawRain"):
                s.callm2("phase-rain"+k,"static","ProbeClientStage",[("i32",index),("str","drawRain")],static_type="Terraria.Main")
                s.callm2("drawRain"+k,"static","ProbeClientDrawRainNow",[],static_type="Terraria.Main")
        s.callm2("afterDraw"+k,"static","ProbeClientPhase",[("i32",index),("str","afterDraw")],static_type="Terraria.Main")
    s.callstatic("Terraria.Main","ProbeClientFinish")
    if sc.get("framingMatrix"):
        s.setf("Main", "mapEnabled", "bool", False)
        offsets=[(0,-1),(0,1),(-1,0),(1,0),(-1,1),(1,1),(-1,-1),(1,-1)]
        x,y=3200,550
        for tid in [147,161]:
            for mask in range(256):
                for variant in range(3):
                    tag=f"matrix.{tid}.{mask}.{variant}"
                    for i,(dx,dy) in enumerate([(0,0)]+offsets):
                        active=(i==0 or bool(mask & (1 << (i-1))))
                        set_tile(s,dict(x=x+dx,y=y+dy,type=tid if active else None,
                                       frameX=0,frameY=0,half=False,slope=0,liquid=0,wall=0))
                        tile_reg(s,x+dx,y+dy)
                        regsetf(s,"bTileHeader2","u8",variant << 4)
                    s.callm2(tag+"call","static","TileFrame",[("i32",x),("i32",y),("bool",False),("bool",False)],static_type="Terraria.WorldGen")
                    s.dump2(tag+".tiles",x,y,x,y)
    return s


def capture(run, sc):
    world = fixture_copy(run, HERE.parent / sc["world"])
    world_hash = sha(world)
    (run/"source").mkdir()
    for source_name in ("timeline.py","candlelib.py","base_probe.py","capture_opening.py","safeio.py","Patch.cs","ClientRecorder.cs","InactiveDd2FilterBootstrap.cs","CaptureCameraProjection.cs","Rename.cs","xnb_size.py","TextFixture.cs"):
        exclusive(run/"source"/source_name,regular(HERE/source_name).read_bytes())
    import capture_opening
    capture_opening.SOURCE_IMAGE=sc["nativeClient"]["sourceImage"]
    host = make_host(run)
    add_instrumentation(run, host)
    import xnb_size
    textures={str(item):xnb_size.size("Item_"+str(item)) for item in sorted({2,8,9,36,94,148,196,593,664,974,3004,3117,3506,3507,3509,5322})}
    exclusive(run/"textures.json",json.dumps(textures,indent=2).encode())
    town=json.loads(regular(HERE.parent/"original-client-asset-bootstrap-audit/assets.json").read_text())
    town.update(json.loads(regular(HERE.parent/"original-client-asset-bootstrap-audit/npc-all-primary-assets.json").read_text()))
    town.update(json.loads(regular(HERE.parent/"original-client-asset-bootstrap-audit/filter-image-assets.json").read_text()))
    if sc.get("drawRain"):
        town["Images/Rain"] = xnb_size.size("Rain")
    exclusive(run/"town-assets.json",json.dumps(town,indent=2).encode())
    exclusive(run/"combat-fonts.json",regular(HERE/"combat-fonts.json").read_bytes())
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
    previous_end = start_tiles
    for index, tick in enumerate(sc["ticks"], 1):
        k = str(index)
        now = tiles(k)
        changed = [cell for cell, old in zip(now, previous) if cell != old]
        previous = now
        # death supplement: the region after every world stage of this update, as changes against the previous
        # end-of-update dump; and the projectile stage's stream
        end = cell_rows(flat[k + ".tilesEnd"], region)
        changed_end = [cell for cell, old in zip(end, previous_end) if cell != old]
        previous_end = end
        rows.append(dict(tick=index, input=tick, player=player_at(k), count=count(k),
                         rng={name: table(f"{k}.{name}") for name in STREAMS + ("UpdateProjectiles",)},
                         slots=slots(k), items=flat[k + ".items"], tilesChanged=changed, tilesChangedEnd=changed_end,
                         draws=[light_at(f"{k}.draw{d}") for d in range(tick["draws"])]))
    report = dict(nativeClient=sc.get("nativeClient"),declaredBestiaryReferenceEqual=False,declaredMouseOversClearBeforeUpdate=True,streamSeeds={name:42 for name in STREAMS},heldFrames=json.loads((run/"textures.json").read_text()),scenario=sc["name"], description=sc["description"], world=sc["world"], worldSha256=world_hash,
                  loadSeed=LOAD_SEED, gameUpdateCount0=GUC0, playerTile=sc["playerTile"],
                  immuneTime=sc["immuneTime"], inventory=sc["inventory"], screen=sc["screen"], tiles=sc["tiles"],
                  region=region, sourceAssembly=sc["nativeClient"]["sourceImage"],sourceSha256=sha(RESOURCES/sc["nativeClient"]["sourceImage"]),desktopSha256=sha(RESOURCES/"Terraria.exe"),runtimeAssemblyIdentity="TerrariaServer",captureCameraProjection={"fullCtorInvoked":False,"fields":{"_captureLock":"new object","_renderQueue":"new Queue<CaptureChunk>","_activeSettings":None,"GPUFields":None,"CaptureModeDisabled":True}},
                  start=dict(player=player_at("start"), light=light_at("start.light"), slots=slots("start"),
                             count=count("start"), tiles=start_tiles,
                             streams={name: table(f"start.{name}") for name in STREAMS + ("UpdateProjectiles",)}),
                  rows=rows)
    if sc.get("framingMatrix"):
        report["framingMatrix"]=[dict(type=tid,mask=mask,variant=variant,
            frame=cell_rows(flat[f"matrix.{tid}.{mask}.{variant}.tiles"],[3200,550,3200,550])[0][7:9])
            for tid in [147,161] for mask in range(256) for variant in range(3)]
    report["textFixture"]=sc.get("textFixture")
    exclusive(run / "native.json", json.dumps(report, separators=(",", ":")).encode())
    last = rows[-1]["count"]
    print(sc["name"], "ticks", len(rows), "ItemCheck", last["ItemCheck"], "StartUse", last["StartUse"],
          "CanPlace", last["CanPlace"], "PlaceIt", last["PlaceIt"], "KillTile", last["KillTile"],
          "sounds", last["PlaceItSound"], "HeldLight", last["HeldLight"], "NewDust", last["NewDust"],
          "tile changes", sum(len(r["tilesChanged"]) for r in rows))


# ---- night-enemy caller supplement (Claude, 2026-11-19): Zombie 3 / Demon Eye 2 as production actors ----
# The dungeon arena lies below the surface, so neither AI's daylight branch applies; the fixture keeps the clock.
ZOMBIE_NEAR = [[0, 3, 3246 * 16 + 30, 566 * 16]]
EYE_NEAR = [[0, 2, 3246 * 16 + 40, 566 * 16 - 40]]


def night_melee(name, description, ticks, actors, life):
    # the Copper Shortsword does not auto-reuse: the button is pressed on odd updates and released on even
    # ones, so a new use starts as soon as the previous one ends (the first captures held it: one use only,
    # failed-attempts/night-melee-held-button/). The NPC's life is declared after its SetDefaults on both sides.
    sc = hurt(name, description, ticks=ticks, actors=actors, immune=1_000_000)
    for index, tick in enumerate(sc["ticks"], 1):
        tick["keys"] = ["MouseLeft"] if index >= 3 and index % 2 == 1 else []
    sc["textFixture"].update(actorLife=[[actors[0][0], life]], english=True)
    return sc


ALL.update(dict(
    night_zombie_melee=lambda: night_melee("night_zombie_melee", "An immune player stabbing a Zombie (declared life 5) that walks up: HitEffect dust, NPCHit1 of each strike, the kill (NPC_Killed_2, five Gore, loot, coins), Gore physics after", 150, ZOMBIE_NEAR, 5),
    night_eye_melee=lambda: night_melee("night_eye_melee", "An immune player stabbing a Demon Eye (declared life 3, one strike: life 8 left it flying off, failed-attempts/night-before-end-slots/) that flies at them: the kill (two Gore, lens rolls, coins)", 150, EYE_NEAR, 3),
    night_zombie_contact=lambda: hurt("night_zombie_contact", "A Zombie walking into a player without immunity: contact Hurt with the Zombie's damage, immunity, second contact", ticks=72, actors=ZOMBIE_NEAR),
    # knocked to the left (the Zombie came from the right) the natural spawn of update 38 reaches the released
    # spawner's "below the rock layer" boundary; from the left the hit knocks the player to the right
    night_zombie_contact_left=lambda: hurt("night_zombie_contact_left", "A Zombie walking in from the left into a player without immunity: contact Hurts with the Zombie's damage, immunity frames, knockback to the right", ticks=72, actors=[[0, 3, 3246 * 16 - 40, 566 * 16]]),
))



# ---- luck-consumer supplement (Claude, 2026-11-19): nonzero Player.luck at the strike, the contact and the loot ----
# A Lucky Horseshoe (+0.05) and a Garden Gnome (tile 567, 1x2) on the floor extension inside the scene scan
# (hasGardenGnomeNearby, +0.2): luck 0.25 from the first scan on.
GNOME = [dict(x=3238, y=564, type=567, frameX=0, frameY=0), dict(x=3238, y=565, type=567, frameX=0, frameY=18)]


def lucky(sc):
    sc["tiles"] = list(sc["tiles"]) + [dict(t) for t in GNOME]
    sc["textFixture"]["armor"] = [[3, 158, 0]]
    return sc


ALL.update(dict(
    luck_melee_slime=lambda: lucky(night_melee("luck_melee_slime", "Luck 0.25 (horseshoe, garden gnome): an immune player stabbing a Blue Slime (declared life 6): DamageVar(+luck) of each strike, RollLuck gel / Slime Staff, the two-roll coin value, RollLuck heals", 150, [[0, 1, 3246 * 16 + 30, 566 * 16]], 6)),
    tile_sets_survey=lambda: (lambda sc: (sc["textFixture"].update(tileSetsSurvey=True), sc)[1])(hurt("tile_sets_survey", "One update; the fixture event carries TileID.Sets.IcesSnow as the game initialised it", ticks=1, actors=[], immune=1_000_000)),
    # night supplement: natural surface night spawns through the session's spawner (OriginalSurfaceNightSpawn);
    # an immune player idle in a closed box on the surface, away from the world spawn, early in the night
    night_surface_spawn=lambda: (lambda sc: (sc["textFixture"].update(nightTime=1000.0), sc)[1])(luck_surface("night_surface_spawn", "Night (time 1000) on the surface at (1950, 300), immune and idle with a shortsword, 1500 updates: natural night births through the released night selection (x 2600 was snow: failed-attempts/night-surface-snow-zone/; x 2250 had a Sunflower's Happy! buff, not modelled: failed-attempts/night-surface-sunflower/)", 3507, ticks=1500, tile=(1950, 300))),
    npc_sets_survey=lambda: (lambda sc: (sc["textFixture"].update(npcSetsSurvey=True), sc)[1])(hurt("npc_sets_survey", "One update; the fixture event carries NPCID.Count, the types whose SetDefaults sets boss, NPCID.Sets.DangerThatPreventsOtherDangers and IsTownPet", ticks=1, actors=[], immune=1_000_000)),
    luck_contact_bones=lambda: lucky(hurt("luck_contact_bones", "Luck 0.25 (horseshoe, garden gnome): Angry Bones contact twice, DamageVar(damage, -luck)", ticks=72, actors=BONES_ON_PLAYER)),
))


# ---- luck-branch coverage (Claude, 2026-11-19): the first luck captures never drew a luck float below 0.25,
# so two caller negatives survived (night-runtime/negatives-run-1.log). These give the branches many chances.
def lucky_long_contact():
    # max life 119: at 120 the legacy session clock stops on rain eligibility (failed-attempts/luck-contact-life-500-weather/)
    sc = lucky(hurt("luck_contact_bones_long", "Luck 0.25, life 119 with a Wood set and a Band of Regeneration: Angry Bones contact for 400 updates, DamageVar(damage, -luck) each hit", ticks=400, actors=BONES_ON_PLAYER, life=119))
    # the sixth hit kills: KillMe's chat message needs the language (failed-attempts/luck-contact-long-no-language/)
    sc["textFixture"].update(lifeMax=119, english=True, armor=[[0, 727, 0], [1, 728, 0], [2, 729, 0], [3, 158, 0], [4, 49, 0]])
    return sc


def lucky_many_slimes():
    # eight Blue Slimes (declared life 6) around the player; an immune player clicking the shortsword: eight
    # kills, each with its own two-roll coin value and RollLuck rolls
    xs = [3246 * 16 + d for d in (-120, -90, -60, -30, 30, 60, 90, 120)]
    actors = [[i, 1, x, 566 * 16] for i, x in enumerate(xs)]
    sc = night_melee("luck_melee_slimes", "Luck 0.25: eight Blue Slimes (declared life 6) around an immune player stabbing in both directions; many kills with luck-dependent loot", 400, actors, 6)
    sc["textFixture"]["actorLife"] = [[i, 6] for i in range(len(actors))]
    # face left for a while, then right, so slimes on both sides are struck
    for index, tick in enumerate(sc["ticks"], 1):
        keys = ["MouseLeft"] if index >= 3 and index % 2 == 1 else []
        if 100 <= index < 104 or 300 <= index < 304:
            keys = keys + ["Left"]
        if 200 <= index < 204:
            keys = keys + ["Right"]
        tick["keys"] = keys
    return lucky(sc)


ALL.update(dict(
    luck_contact_bones_long=lambda: lucky_long_contact(),
    luck_melee_slimes=lambda: lucky_many_slimes(),
))


# ---- time-caller supplement (Claude, 2026-11-19): Main.UpdateTime through the staged release modules ----
def timed(name, description, ticks, clock=None, check=None, life=100, tile=(1950, 300)):
    sc = luck_surface(name, description, 3507, ticks=ticks, tile=tile)
    sc["textFixture"].update(english=True, life=life, lifeMax=life)
    if clock is not None:
        sc["textFixture"]["fixtureClock"] = list(clock)
    if check is not None:
        sc["textFixture"]["checkForSpawns"] = check
    return sc


def rain_scenario(name, description, ticks):
    sc = timed(name, description, ticks)
    sc["textFixture"]["fixtureRain"] = [20000, 0.6]
    sc["drawRain"] = True
    return sc


def weathered(name, description, ticks, seed=20261119, wind=0.25):
    sc = rain_scenario(name, description, ticks)
    # declared outer weather: no wind reset (Guid entropy) and no cloud reroll inside the run, no ambience attempt
    sc["textFixture"]["fixtureWeather"] = dict(seed=seed, windTarget=wind, windCurrent=wind, windCounter=5000,
        extremeWindCounter=20, weatherCounter=5000, numClouds=60, numCloudsTemp=60, cloudBGActive=0.0, cloudBGAlpha=0.0,
        ambientCounter=0, ambienceDelay=5000, atmo=1.0)
    return sc


def weathered_dry(name, description, ticks, **overrides):
    sc = timed(name, description, ticks)
    sc["drawRain"] = True
    w = dict(seed=20261120, windTarget=0.25, windCurrent=0.25, windCounter=5000, extremeWindCounter=20,
             weatherCounter=5000, numClouds=60, numCloudsTemp=60, cloudBGActive=0.0, cloudBGAlpha=0.0,
             ambientCounter=0, ambienceDelay=5000, atmo=1.0)
    w.update(overrides)
    sc["textFixture"]["fixtureWeather"] = w
    return sc


def census_house(name, description, door):
    # the luck_surface box at (1950, 300): interior x 1942..1958, y 294..299, floor row 300
    sc = timed(name, description, 30, check=7199)
    sc["textFixture"].pop("actors", None)
    house = [dict(x=x, y=y, type=None, wall=4, liquid=0) for x in range(1942, 1959) for y in range(294, 300)]
    house += [dict(t) for t in (
        [dict(x=1948 + i, y=298 + j, type=14, frameX=18 * i, frameY=18 * j) for i in range(3) for j in range(2)]
        + [dict(x=1952, y=298 + j, type=15, frameX=0, frameY=18 * j) for j in range(2)]
        + [dict(x=1955, y=296, type=4, frameX=0, frameY=0)])]
    if door:
        house += [dict(x=1941, y=297 + j, type=10, frameX=0, frameY=18 * j) for j in range(3)]
    sc["tiles"] = list(sc["tiles"]) + house
    sc["textFixture"]["townHome"] = [[0, 1945, 300, False]]
    return sc


ALL.update(dict(
    time_day_life120=lambda: timed("time_day_life120", "Day, max life 120 (rain eligibility draws every update), surface box at 1950, 300 updates", 300, life=120),
    time_dusk=lambda: timed("time_dusk", "Day at time 53990: dusk at update 11 (StartNight: critters, starfall, meteor / blood-moon / Eye rolls, lanterns, mystic logs), then night", 120, clock=(True, 53990.0)),
    time_dawn=lambda: timed("time_dawn", "Night at time 32390: dawn at update 11 (StartDay: angler quest, seasons, party, invasions), then day", 120, clock=(False, 32390.0)),
    # the world's own NPCs kept (no "actors" in the fixture): the census runs QuickFindHome on the housed town NPCs
    time_census_town=lambda: (lambda sc: (sc["textFixture"].pop("actors", None), sc)[1])(timed("time_census_town", "Day, Main.checkForSpawns 7199, the world's own NPCs kept: the census at update 1 with QuickFindHome of every housed town NPC", 30, check=7199)),
    time_census_house=lambda: census_house("time_census_house", "Census at update 1 with the Guide housed in a declared wood house (walls, door, table, chair, torch): QuickFindHome keeps it", True),
    time_census_house_broken=lambda: census_house("time_census_house_broken", "The same house without its door: QuickFindHome makes the Guide homeless", False),
    weather_rain=lambda: weathered("weather_rain", "Declared ongoing rain (rainTime 20000, maxRaining 0.6) and declared outer weather (seed 20261119, wind 0.25): DoUpdate's weather block (MakeRain, updateCloudLayer, UpdateWeather) every update, DrawRain (Rain.Update, splash dust) every draw", 120),
    weather_dry=lambda: weathered_dry("weather_dry", "No rain, declared outer weather (seed 20261120, wind 0.25): DoUpdate's weather block at cloudAlpha 0 every update (no MakeRain), DrawRain over an empty pool", 120),
    weather_counters=lambda: (lambda sc: (sc["textFixture"].update(fixtureRain=[20000, 0.6]), sc)[1])(weathered_dry("weather_counters", "Declared rain and outer weather with short counters: the weather counter expires at update 40 (cloud reroll), the cloud background timer at 20.5 runs out under rain, the AmbienceServer attempts at update 30", 120, seed=20261121, weatherCounter=40, cloudBGActive=20.5, ambienceDelay=30)),
    rain_spawn_day=lambda: (lambda sc: (sc["textFixture"].update(fixtureRain=[20000, 0.6]), sc)[1])(timed("rain_spawn_day", "Declared rain (no weather block, no drops) by day (time 19000) at (1950, 300), 3000 updates: natural SpawnAnNPC attempts through the rain gates (rain critters, Flying Fish, Umbrella Slime)", 3000, clock=(True, 19000.0))),
    time_rain=lambda: rain_scenario("time_rain", "Declared ongoing rain (rainTime 20000, maxRaining 0.6): MakeRain and UpdateWeather's rain branches every update, DrawRain (Rain.Update, splash dust) every draw", 120),
    housing_survey=lambda: (lambda sc: (sc["textFixture"].update(housingSurvey=True), sc)[1])(hurt("housing_survey", "One update; the fixture event carries the static tables, scalars and room statics of WorldGen.QuickFindHome", ticks=1, actors=[], immune=1_000_000)),
    time_census=lambda: timed("time_census", "Day, Main.checkForSpawns 7199: the town census at update 1 (QuickFindHome of housed town NPCs, the Old Man rule, Next(40))", 30, check=7199),
))


# ---- G02 coverage-2 (Claude, 2026-11-20): captures that close declared caller-negative holes of the frozen
# G02 package (.lake/forest-desktop-integration/g02-release/coverage-2/NOTES.md). Existing scenarios unchanged.
def g02_cavern(name, tile, ticks):
    # an immune idle player in the luck_surface dirt box deep in the cavern layer (rockLayer 419): the natural
    # underground spawner's cavern branch; the scenario is kept only where the first birth the session cannot
    # simulate is NPC.cavernMonsterType[a, b] (IL_c93f)
    return luck_surface(name, "Idle immune player in a closed dirt box at %r (cavern layer) for %d updates: natural underground "
                        "births until the first one the session has no actor for, the world's cavern monster (IL_c93f)" % (tile, ticks),
                        3507, ticks=ticks, tile=tile)


# Copper Shortsword stabs with five Lucky (prefix 68, +4 crit) accessories: GetWeaponCrit 24 instead of the unprefixed
# 4. The replay declares inventory stacks without a prefix byte (Stack.ofItem), so a prefixed shortsword cannot be
# declared; accessory prefixes are declared through the fixture's armor rows (Item.Prefix, checked by TextFixture.cs).
LUCKY_ACCESSORIES = [[3, 49, 68], [4, 285, 68], [5, 216, 68], [6, 111, 68], [7, 156, 68]]


def g02_prefixed_stab():
    sc = hurt("g02_prefixed_stab", "An immune player with five Lucky accessories (melee crit 4 + 5 * 4 = 24) stabbing the Angry Bones "
              "standing on them with the Copper Shortsword, a new press every other update: every stab strike rolls "
              "Next(1, 101) <= 24 with the stored stab crit", ticks=240, actors=BONES_ON_PLAYER, immune=1_000_000,
              armor=LUCKY_ACCESSORIES)
    for index, tick in enumerate(sc["ticks"], 1):
        tick["keys"] = ["MouseLeft"] if index >= 3 and index % 2 == 1 else []
    return sc


ALL.update(dict(
    g02_prefixed_stab=g02_prefixed_stab,
    # positions from the coverage-2 search (search/summary.jsonl): the first natural birth is the Giant Shelly 496 =
    # cavernMonsterType[1, b] of worldID 75846583 (worldID 0 gives 501 / 506 there)
    g02_cavern_spawn=lambda: g02_cavern("g02_cavern_spawn", (2050, 880), 600),
    # the same branch after 372 simulated updates, preceded by a natural Old Shaking Chest (685) birth
    g02_cavern_spawn_chest=lambda: g02_cavern("g02_cavern_spawn_chest", (2350, 880), 600),
))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("scenario", choices=sorted(ALL))
    p.add_argument("--dedicated",action="store_true")
    p.add_argument("--audio",action="store_true")
    p.add_argument("--server-image",action="store_true")
    args = p.parse_args()
    sc = ALL[args.scenario]()
    sc["bestiaryPlaceholder"]=True
    sc["declaredBestiaryReferenceEqual"]=False
    sc["declaredMouseOversClearBeforeUpdate"]=True
    sc["name"] += "-"+("dedicated" if args.dedicated else "real-client")+("-audio-on" if args.audio else "-audio-off")
    sc["nativeClient"]={"dedServ":args.dedicated,"gameMenu":False,"netMode":0,"audioSupported":args.audio,"maxDustToDraw":6000,"soundVolume":1,"ambientVolume":1,"isSelectedApplication":True,"dustStage":True,"drawDustExecuted":False,"sourceImage":"TerrariaServer.exe" if args.server_image else "Terraria.exe","runtimeIdentity":"TerrariaServer","captureCameraProjection":True,"sdlDummyNonGpuWindow":True}

    with private_run("run-" + args.scenario) as run:
        print("capturing", run, flush=True)
        exclusive(run / "scenario.json", json.dumps(sc, indent=1).encode())
        capture(run, sc)
