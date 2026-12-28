"""Declared input timelines for the client-caller replay. Nothing here is derived from an original output.

One timeline entry is one `DoUpdateInWorld_Inner` (one local `Player.Update`) followed by `draws` world draws.
Inputs are what the input poll and the preceding draw's UI leave for that update:
  keys            held triggers (MouseLeft, Hotbar1..Hotbar10, Throw, Left, Right, Jump, Down)
  wheel           hotbar scroll steps (PlayerInput.ScrollWheelDelta = -120 * wheel)
  mouseInterface  Player.mouseInterface as the preceding draw left it
  inventoryOpen   Main.playerInventory
  changeItem      Player.changeItem left by the hotbar's draw (a hotbar click), or None
  cursor          None, or [type, stack] the UI put on Main.mouseItem before this update ([0, 0] clears it)
  slots           [[slot, type, stack]] inventory slots the UI rewrote before this update
  mouse           Main.mouseX / mouseY (screen pixels); camera: Main.screenPosition for the update and its draws
  mouseRight      Main.mouseRight; mouseRightRelease: Main.mouseRightRelease (true on the first update of a press)
  draws           world draws after this update (each one `DoDraw`'s lighting calls)
  drawsBefore     world draws before this update (only used for the entry-order probe)
  between         None, or {"after": k, "cursor": [type, stack], "slots": [...]}: what the UI of draw k (0-based)
                  of this entry did to the cursor and inventory before the next draw / update
Draw counts follow a fixed declared pattern unless a step states them.
"""

SHORTSWORD, PICKAXE, AXE = 3507, 3509, 3506
WATER, PEACE, SHADOW = 148, 3117, 5322
DIRT, WOOD = 2, 9
SCREEN = (1920, 1080)
DUNGEON_TILE = (3246, 566)
SPAWN_TILE = (2102, 307)      # spawnTileX / spawnTileY of the seed-42 world header


def camera_for(tile):
    # The session camera centres the player's hitbox (20x42) on the screen, in whole pixels.
    x, y = tile
    return [x * 16 - 2 + 10 - SCREEN[0] // 2, y * 16 - 42 + 21 - SCREEN[1] // 2]


PATTERN = (1, 1, 0, 2, 1, 3, 1, 0, 0, 1, 5, 1, 1, 2, 0, 1)


class Timeline:
    def __init__(self, name, description, world="forest-desktop-integration/mechanic-hurt/post-skeletron.wld",
                 tile=DUNGEON_TILE, inventory=None, camera=None, mouse=(1100, 400), pattern=PATTERN):
        self.sc = dict(name=name, description=description, world=world, playerTile=list(tile) if tile else None,
                       immuneTime=1_000_000, screen=list(SCREEN), ticks=[],
                       inventory=[list(x) for x in (inventory if inventory is not None else [
                           (0, SHORTSWORD, 1), (1, PICKAXE, 1), (2, AXE, 1), (3, SHADOW, 1), (4, PEACE, 2),
                           (5, WATER, 3), (9, DIRT, 50), (12, WOOD, 20), (20, PEACE, 1)])])
        self.camera = list(camera) if camera else camera_for(tile if tile else SPAWN_TILE)
        self.mouse = list(mouse)
        self.inventory_open = False
        self.pattern = pattern

    def tick(self, n=1, keys=(), wheel=0, ui=False, inv=None, change=None, cursor=None, slots=(), draws=None,
             mouse=None, camera=None, before=0, between=None, right=False):
        if inv is not None:
            self.inventory_open = inv
        if mouse is not None:
            self.mouse = list(mouse)
        if camera is not None:
            self.camera = list(camera)
        for i in range(n):
            first = i == 0
            count = draws if draws is not None else self.pattern[len(self.sc["ticks"]) % len(self.pattern)]
            self.sc["ticks"].append(dict(
                keys=sorted(keys), wheel=wheel if first else 0, scrollWheelDelta=-120 * wheel if first else 0,
                mouseInterface=ui, inventoryOpen=self.inventory_open,
                changeItem=change if first else None, cursor=list(cursor) if (cursor is not None and first) else None,
                slots=[list(x) for x in slots] if first else [], mouse=list(self.mouse), camera=list(self.camera),
                draws=count, drawsBefore=before if first else 0, between=between if first else None,
                mouseRight=right, mouseRightRelease=right and first))
        return self

    def done(self):
        for t in self.sc["ticks"]:
            assert t["between"] is None or t["between"]["after"] < t["draws"] - 1
        return self.sc


L = ["MouseLeft"]


def hotbar(n):
    return ["Hotbar%d" % n]


def smoke():
    t = Timeline("smoke", "host feasibility: keys, cursor, draws")
    t.tick(2)
    t.tick(1, keys=hotbar(2))
    t.tick(3, keys=L)
    t.tick(1, inv=True, cursor=[SHADOW, 1], slots=[[3, 0, 0]], draws=2)
    t.tick(4, draws=1)
    t.tick(1, cursor=[0, 0], slots=[[3, SHADOW, 1]])
    t.tick(3, draws=0)
    t.tick(2, inv=False, keys=["Throw"])
    return t.done()


def a_hotbar():
    t = Timeline("a_hotbar", "A: number keys while idle, same-slot re-press, switch requested during a swing "
                             "(buffered until the animation and itemTime end, held mouse starts the new item), "
                             "hotbar scroll, hotbar click, empty slot, two keys at once, AFK threshold")
    t.tick(3)
    t.tick(1, keys=hotbar(2))                      # idle switch to the pickaxe
    t.tick(2)
    t.tick(2, keys=hotbar(2))                      # same slot held two updates: AFK reset, no sound
    t.tick(6)
    t.tick(1, keys=hotbar(1))                      # back to the shortsword
    t.tick(4)
    t.tick(5, keys=L)                              # start a shortsword stab, mouse held
    t.tick(1, keys=L + hotbar(2))                  # request the pickaxe mid-animation: buffered
    t.tick(30, keys=L)                             # held: the pickaxe starts when the stab and itemTime end
    t.tick(1, keys=L + hotbar(3))                  # request the axe mid-swing
    t.tick(1, keys=L + hotbar(1))                  # replace the pending request by the shortsword
    t.tick(3, keys=L)
    t.tick(40)                                     # released: the swing ends, the pending change applies idle
    t.tick(1, keys=L)                              # one-update tap
    t.tick(2)
    t.tick(1, keys=hotbar(3))                      # request while the tap's animation still runs, mouse up
    t.tick(1, keys=hotbar(3))
    t.tick(25)
    t.tick(1, wheel=1)                             # scroll forward from slot 2 → 3 (shadow candle), idle
    t.tick(3)
    t.tick(1, wheel=-1)                            # back to 2
    t.tick(1, wheel=-1)                            # 1
    t.tick(1, wheel=-1)                            # 0
    t.tick(1, wheel=-1)                            # wraps to 9 (dirt)
    t.tick(4)
    t.tick(1, wheel=2, keys=hotbar(1))             # key first (slot 0), then scroll two from it → 2
    t.tick(3)
    t.tick(1, keys=L, ui=True, change=1)           # hotbar click: changeItem with the mouse over the bar
    t.tick(2, keys=L, ui=True)
    t.tick(3)
    t.tick(1, keys=hotbar(8))                      # empty hotbar slot
    t.tick(3, keys=L)                              # nothing to use
    t.tick(1, keys=L + hotbar(1))                  # held mouse, switch from the empty slot to the shortsword
    t.tick(8, keys=L)
    t.tick(1, keys=L + hotbar(1) + hotbar(3))      # two keys: the highest slot wins
    t.tick(45, keys=L)
    t.tick(1, keys=hotbar(2) + L, wheel=-1)        # key (slot 1), then scroll back to 0, while swinging
    t.tick(40)
    t.tick(1, keys=hotbar(1))
    t.tick(320)                                    # idle past the AFK threshold
    t.tick(1, keys=hotbar(1))                      # same-slot press resets AFK
    t.tick(10)
    return t.done()


def b_shadow():
    t = Timeline("b_shadow", "B: inventory open, a shadow candle on the cursor while idle and during a swing, "
                             "cursor cleared, cursor swapped, the candle in a hotbar slot selected by key and wheel")
    t.tick(4)
    t.tick(3, inv=True)
    t.tick(1, cursor=[SHADOW, 1], slots=[[3, 0, 0]])          # pick the shadow candle up from slot 3
    t.tick(14)
    t.tick(1, cursor=[0, 0], slots=[[3, SHADOW, 1]])          # put it back
    t.tick(14)
    t.tick(1, cursor=[SHADOW, 1], slots=[[3, 0, 0]])
    t.tick(9)
    t.tick(1, cursor=[DIRT, 50], slots=[[3, SHADOW, 1], [9, 0, 0]])   # swap the cursor with the dirt stack
    t.tick(9)
    t.tick(1, cursor=[0, 0], slots=[[9, DIRT, 50]])
    t.tick(12)
    t.tick(4, keys=L)                                         # stab, inventory open, mouse in the world
    t.tick(1, keys=L, cursor=[SHADOW, 1], slots=[[3, 0, 0]])  # the candle reaches the cursor mid-stab
    t.tick(2, keys=L)
    t.tick(40)                                                # released: the override waits for the stab to end
    t.tick(1, cursor=[0, 0], slots=[[3, SHADOW, 1]])
    t.tick(6)
    t.tick(1, keys=L)                                         # tap, then the candle arrives the same stab
    t.tick(1, cursor=[SHADOW, 1], slots=[[3, 0, 0]])
    t.tick(30)
    t.tick(1, cursor=[0, 0], slots=[[3, SHADOW, 1]])
    t.tick(8)
    t.tick(1, inv=False)
    t.tick(1, keys=hotbar(4))                                 # held shadow candle in a hotbar slot
    t.tick(12)
    t.tick(1, keys=hotbar(1))
    t.tick(12)
    t.tick(1, wheel=-1)                                       # scroll to the dirt
    t.tick(1, wheel=-6)                                       # 9 → 3 shadow
    t.tick(10)
    t.tick(1, keys=hotbar(1))
    t.tick(8)
    t.tick(4, keys=L)                                         # stab, then key to the candle mid-stab (buffered)
    t.tick(1, keys=hotbar(4))
    t.tick(30)
    t.tick(1, keys=hotbar(2))
    t.tick(8)
    return t.done()


def b_peace_water():
    t = Timeline("b_peace_water", "B: peace and water candles on the cursor and in hotbar slots (buffs 157 and 86). "
                                  "Holding them makes the original draw UpdatePlayers randoms in "
                                  "ItemCheck_EmitHeldItemLight, which the production session does not: that stream is "
                                  "a tolerated, reported difference in this scenario")
    t.tick(4)
    t.tick(3, inv=True)
    t.tick(1, cursor=[PEACE, 2], slots=[[4, 0, 0]])
    t.tick(14)
    t.tick(1, cursor=[0, 0], slots=[[4, PEACE, 2]])
    t.tick(14)
    t.tick(1, cursor=[WATER, 3], slots=[[5, 0, 0]])
    t.tick(9)
    t.tick(1, cursor=[PEACE, 2], slots=[[5, WATER, 3], [4, 0, 0]])   # swap water for peace on the cursor
    t.tick(9)
    t.tick(1, cursor=[SHADOW, 1], slots=[[4, PEACE, 2], [3, 0, 0]])  # swap peace for shadow
    t.tick(9)
    t.tick(1, cursor=[0, 0], slots=[[3, SHADOW, 1]])
    t.tick(10)
    t.tick(4, keys=L)
    t.tick(1, keys=L, cursor=[PEACE, 1], slots=[[4, PEACE, 1]])      # one peace candle mid-stab (right click)
    t.tick(2, keys=L)
    t.tick(40)
    t.tick(1, cursor=[0, 0], slots=[[4, PEACE, 2]])
    t.tick(8)
    t.tick(1, inv=False)
    t.tick(1, keys=hotbar(5))                                 # peace
    t.tick(12)
    t.tick(1, keys=hotbar(4))                                 # shadow
    t.tick(12)
    t.tick(1, keys=hotbar(6))                                 # water
    t.tick(12)
    t.tick(1, keys=hotbar(1))
    t.tick(12)
    return t.done()


def c_draws():
    t = Timeline("c_draws", "C: 0, 1 and many LightTiles between updates, repeated draws inside one update count "
                            "(the Scan cache), walking between scans, the entry renderNow triple after idle updates",
                 pattern=(0,))
    t.tick(5)                                                 # five updates before the first world draw
    t.tick(1, draws=1)                                        # entry draw: renderNow, three LightTiles
    t.tick(1, keys=hotbar(4), draws=0)                        # shadow candle selected, no draw
    t.tick(3, draws=0)
    t.tick(1, draws=1)                                        # state 3
    t.tick(1, draws=1)                                        # state 0
    t.tick(1, draws=1)                                        # state 1: scan sees the candle
    t.tick(1, draws=0)
    t.tick(1, keys=hotbar(1), draws=9)                        # nine draws in one update count: two state-1 scans
    t.tick(2, draws=0)
    t.tick(1, keys=hotbar(4), draws=4)
    t.tick(1, draws=8)
    t.tick(1, keys=hotbar(1), draws=3)
    t.tick(1, inv=True, cursor=[DIRT, 50], slots=[[9, 0, 0]], draws=2)
    # The UI swaps the cursor between two scans of the same update count: the second scan is cached.
    t.tick(1, draws=10, between=dict(after=2, cursor=[SHADOW, 1], slots=[[3, 0, 0], [9, DIRT, 50]]))
    t.tick(1, draws=6)
    t.tick(1, draws=9, between=dict(after=1, cursor=[DIRT, 50], slots=[[3, SHADOW, 1], [9, 0, 0]]))
    t.tick(1, draws=5)
    t.tick(1, cursor=[0, 0], slots=[[9, DIRT, 50]], draws=3)
    t.tick(1, inv=False, draws=4)
    t.tick(1, keys=hotbar(4), draws=1)
    t.tick(12, keys=["Right"], draws=1)                       # walking: the centre moves every update
    t.tick(1, keys=["Right"], draws=8)                        # repeated scans at one centre
    t.tick(6, keys=["Left"], draws=2)
    t.tick(1, keys=hotbar(1), draws=0)
    t.tick(6, keys=["Left"], draws=3)
    t.tick(10, draws=1)
    t.tick(3, keys=["Jump"], draws=1)
    t.tick(30, draws=1)
    return t.done()


def d_mouse():
    t = Timeline("d_mouse", "D: blockMouse across override changes, presses that began over an interface "
                            "(delayUseItem), held mouse through buffered key changes")
    t.tick(3, inv=True)
    t.tick(6, keys=L)                                         # stab with the mouse held
    t.tick(1, keys=L, cursor=[SHADOW, 1], slots=[[3, 0, 0]])  # candle on the cursor while held
    t.tick(30, keys=L)                                        # override when the stab ends: blockMouse sticks
    t.tick(1)                                                 # release clears blockMouse
    t.tick(3)
    t.tick(1, cursor=[0, 0], slots=[[3, SHADOW, 1]])          # cursor cleared: selection restored
    t.tick(4)
    t.tick(3, keys=L, ui=True)                                # press that began over the inventory
    t.tick(6, keys=L)                                         # dragged into the world: delayUseItem holds it
    t.tick(2)
    t.tick(8, keys=L)                                         # a fresh press works
    t.tick(1, keys=L, ui=True)                                # held press moves over the interface mid-stab
    t.tick(12, keys=L, ui=True)
    t.tick(8, keys=L)
    t.tick(30)
    t.tick(5, keys=L)                                         # stab again
    t.tick(1, keys=L, cursor=[SHADOW, 1], slots=[[3, 0, 0]])
    t.tick(20, keys=L)                                        # override, blocked
    t.tick(1, keys=L, cursor=[0, 0], slots=[[3, SHADOW, 1]])  # cursor cleared while still held and blocked
    t.tick(20, keys=L)                                        # restored to the shortsword, still blocked
    t.tick(1, keys=L, ui=True)                                # blocked press moves over the interface
    t.tick(3, keys=L)
    t.tick(2)
    t.tick(1, inv=False, keys=hotbar(8))                      # empty slot
    t.tick(4, keys=L)                                         # held on the empty slot
    t.tick(1, keys=L + hotbar(2))                             # buffered key change with the mouse held: release is forced
    t.tick(30, keys=L)
    t.tick(1, keys=L + hotbar(1))
    t.tick(40, keys=L)
    t.tick(1, keys=L, ui=True, change=1)                      # hotbar click during a held stab
    t.tick(20, keys=L, ui=True)
    t.tick(20, keys=L)
    t.tick(30)
    return t.done()


def e_drop():
    t = Timeline("e_drop", "E: cursor item with the inventory closed (dropItemCheck returns it before "
                           "SelectedItemState.Update), Q drop of the selected slot and of the cursor item")
    t.tick(3)
    t.tick(1, cursor=[PEACE, 1], slots=[[20, 0, 0]])          # cursor item, inventory closed, idle: never held
    t.tick(5)
    t.tick(4, keys=L)                                         # stab
    t.tick(1, keys=L, cursor=[SHADOW, 1], slots=[[3, 0, 0]])  # cursor item arrives mid-stab, inventory closed
    t.tick(30)
    t.tick(1, keys=hotbar(10))                                # dirt
    t.tick(3)
    t.tick(2, keys=["Throw"])                                 # Q: drop the selected stack
    t.tick(140)                                               # it falls and is picked up again
    t.tick(1, inv=True, cursor=[SHADOW, 1], slots=[[3, 0, 0]])
    t.tick(6)
    t.tick(1, keys=["Throw"])                                 # Q with a cursor item: the cursor item is thrown
    t.tick(140)
    t.tick(1, inv=False, keys=hotbar(2))
    t.tick(3)
    t.tick(6, keys=L)                                         # pickaxe swing
    t.tick(3, keys=L + ["Throw"])                             # Q during the swing: no drop until it ends
    t.tick(30, keys=["Throw"])
    t.tick(130)
    return t.done()


def e2_drop_held():
    t = Timeline("e2_drop_held", "E: Q drop with the mouse held (DropSelectedItem sets delayUseItem), then a key "
                                 "change under the same held press, release, and a fresh press")
    t.tick(3)
    t.tick(1, keys=hotbar(10))                                # dirt
    t.tick(3)
    t.tick(1, keys=L + ["Throw"])                             # press and Q in the same update, idle
    t.tick(4, keys=L)
    t.tick(1, keys=L + hotbar(1))                             # buffered change to the shortsword under the held press
    t.tick(25, keys=L)                                        # the drop's delayUseItem keeps the press from stabbing
    t.tick(2)
    t.tick(8, keys=L)                                         # fresh press
    t.tick(20)
    return t.done()


def e3_right_click_drop():
    t = Timeline("e3_right_click_drop", "E: right click in the world with a cursor item (DropSelectedItem's "
                                        "delayUseItem branch) while the left button is pressed too")
    t.tick(3, inv=True)
    t.tick(1, cursor=[SHADOW, 1], slots=[[3, 0, 0]])
    t.tick(5)
    t.tick(1, keys=L, right=True)                             # both buttons in the same update
    t.tick(12, keys=L)                                        # left still held: the drop delays item use
    t.tick(2)
    t.tick(6, keys=L)                                         # fresh press: stab
    t.tick(30)
    t.tick(1, cursor=[DIRT, 50], slots=[[9, 0, 0]])
    t.tick(4)
    t.tick(3, right=True)                                     # right click alone, held three updates
    t.tick(40)
    return t.done()


def f_surface():
    t = Timeline("f_surface", "World spawn on the surface (no placed candle in range): the held water candle is the "
                              "only source of ZoneWaterCandle and buff 86; peace and shadow alongside. Water and peace "
                              "draw the tolerated ItemCheck_EmitHeldItemLight randoms", tile=None)
    t.tick(6)
    t.tick(1, keys=hotbar(4))                                 # shadow first: the stream is still exact
    t.tick(10)
    t.tick(1, keys=hotbar(1))
    t.tick(8)
    t.tick(1, keys=hotbar(6))                                 # water candle by key
    t.tick(12)
    t.tick(1, keys=hotbar(1))
    t.tick(10)
    t.tick(1, inv=True, cursor=[WATER, 3], slots=[[5, 0, 0]])
    t.tick(10)
    t.tick(1, cursor=[0, 0], slots=[[5, WATER, 3]])
    t.tick(10)
    t.tick(1, inv=False, keys=hotbar(5))                      # peace
    t.tick(10)
    t.tick(1, keys=hotbar(1))
    t.tick(10)
    return t.done()


def x_candle_use():
    t = Timeline("x_candle_use", "Boundary probe (expected to differ): a fresh press with a candle as the effective "
                                 "item starts the original's placement animation; the session has no candle placement")
    t.tick(3, inv=True)
    t.tick(1, keys=L, cursor=[SHADOW, 1], slots=[[3, 0, 0]])  # press and cursor item in the same update, idle
    t.tick(20, keys=L)
    t.tick(5)
    return t.done()


def y_entry_order():
    t = Timeline("y_entry_order", "Entry-order probe: a world draw before the first update. The original's scan cache "
                                  "holds GameUpdateCount 65536 from the entry scan", pattern=(1,))
    t.tick(1, before=1)
    t.tick(8)
    return t.done()


def y_entry_blackfade():
    t = Timeline("y_entry_blackfade", "Entry probe: the original runs Player.Spawn's real BlackFadeCameraTeleport "
                                      "(Main.UpdateSceneMetrics with the PerspectivePlayer) with a shadow candle in "
                                      "the entry slot 0; the production entry is unchanged", pattern=(1,),
                 inventory=[(0, SHADOW, 1), (1, PICKAXE, 1), (2, AXE, 1), (3, SHORTSWORD, 1)])
    t.sc["entry"] = "blackFade"
    t.tick(8)
    return t.done()


def _respawn(name, description, tile):
    # Root addition: a declared dead local player whose respawnTimer runs out, so the original reaches
    # Player.UpdateDead -> Player.Spawn(ReviveFromDeath) -> StartCameraTransitionForPlayerTeleport.
    t = Timeline(name, description, tile=tile,
                 inventory=[(0, SHADOW, 1), (1, PICKAXE, 1), (2, SHORTSWORD, 1)])
    t.sc["death"] = dict(respawnTimer=6)
    t.tick(6, keys=hotbar(3) + L)                   # dead: the local control block is not reached
    after = camera_for(SPAWN_TILE)
    t.tick(4, camera=after)                         # alive with the shadow candle; no press (placing is another module)
    t.tick(3, keys=hotbar(3) + L)                   # shortsword by key with a press
    t.tick(12)
    t.tick(20, keys=L)                              # a fresh press
    t.tick(2, keys=hotbar(1))                       # back to the shadow candle
    t.tick(14)
    return t.done()


def g_respawn_far():
    return _respawn("g_respawn_far", "Respawn far beyond Main.BlackFadeDist (dungeon to world spawn): "
                    "BlackFadeCameraTeleport's renderNow and direct scan with a held shadow candle", DUNGEON_TILE)


def g_respawn_near():
    return _respawn("g_respawn_near", "Respawn within Main.BlackFadeDist of the world spawn: the camera pans, "
                    "no black fade, no direct scan", (SPAWN_TILE[0] + 40, SPAWN_TILE[1] - 10))


ALL = dict(g_respawn_far=g_respawn_far, g_respawn_near=g_respawn_near, y_entry_blackfade=y_entry_blackfade, smoke=smoke, a_hotbar=a_hotbar, b_shadow=b_shadow, b_peace_water=b_peace_water, c_draws=c_draws,
           d_mouse=d_mouse, e_drop=e_drop, e2_drop_held=e2_drop_held, e3_right_click_drop=e3_right_click_drop,
           f_surface=f_surface, x_candle_use=x_candle_use, y_entry_order=y_entry_order)


# ---- added for .lake/original-held-item-light (declared inputs only) ----
TORCH, CANDLE = 8, 105
HELD_LIGHT_INVENTORY = [(0, SHORTSWORD, 1), (1, PICKAXE, 1), (2, AXE, 1), (3, SHADOW, 1), (4, PEACE, 2), (5, WATER, 3),
                        (6, TORCH, 30), (7, CANDLE, 5), (9, DIRT, 50), (12, WOOD, 20)]


def _held_light(t):
    t.tick(6)
    t.tick(1, keys=hotbar(7))                                 # torch
    t.tick(120)
    t.tick(20, keys=["Right"])
    t.tick(30, keys=["Left"])
    t.tick(20)
    t.tick(1, keys=hotbar(8))                                 # candle
    t.tick(60)
    t.tick(20, keys=["Left"])
    t.tick(1, keys=hotbar(6))                                 # water candle
    t.tick(20, keys=["Right"])
    t.tick(30, keys=["Left"])
    t.tick(30)
    t.tick(1, keys=hotbar(5))                                 # peace candle
    t.tick(20, keys=["Left"])
    t.tick(30)
    t.tick(15, keys=["Right", "Jump"])
    t.tick(30)
    t.tick(1, keys=hotbar(7))                                 # torch again, facing right
    t.tick(60)
    t.tick(1, keys=hotbar(1))
    t.tick(10)
    return t.done()


def h_torch_surface():
    return _held_light(Timeline("h_torch_surface", "held torch 8, candle 105, water and peace candles while idle, "
                                "walking both ways and jumping at the world spawn; no mouse press", tile=None,
                                inventory=HELD_LIGHT_INVENTORY))


def h_torch_dungeon():
    return _held_light(Timeline("h_torch_dungeon", "the same held-light timeline at the dungeon tile",
                                inventory=HELD_LIGHT_INVENTORY))


ALL.update(h_torch_surface=h_torch_surface, h_torch_dungeon=h_torch_dungeon)
