"""Native-input session driver for vanilla 1.4.5.8 (local player 1 on a seed42 copy).
Per tick, in the order of one vanilla frame:
  UPDATE : Main.SwapRandom("UpdatePlayers"); PlayerInput.Triggers.Current.KeyStatus <- held keys; Main.mouseX/Y <- mouse tile;
           Main.player[1].Update(1)   (native local block: CopyInto, ToggleInv, hotbar changeItem, dropItemCheck,
                                       UpdateNearbyCraftingTiles/AdjTiles, ItemCheck -> PickTile/axe/PlaceThing, GrabItems)
           Main.SwapRandom("UpdateItems"); Main.instance.UpdateWorld_Items()
  DRAW   : every frame, in Main.DoDraw order: the hold-to-repeat block (stackCounter / stackDelay 7..2 / superFastStack,
           transcribed IL_01d0-0298); player.mouseInterface = false (lastMouseInterface not tracked);
           while the inventory is open: Recipe.UpdateRecipeList(); Main.mouseLeft/mouseLeftRelease from the held key;
           Main.HoverOverCraftingItemButton(i) when the mouse is over crafting entry i; Main.DrawInterface_26_InterfaceLogic3()
           (closes player.chest when the inventory is closed); then the stackSplit lines after
           DrawInterface (stackSplit = 0 if no mouse button is held; then if > 0: stackSplit--)."""
import json, struct
from craftlib import *

PF = [("position", "vec2"), ("velocity", "vec2"), ("direction", "i32"), ("controlUseItem", "bool"), ("controlInv", "bool"),
      ("controlDown", "bool"), ("controlJump", "bool"), ("itemAnimation", "i32"), ("itemTime", "i32"), ("toolTime", "i32"),
      ("tileTargetX", "i32"), ("tileTargetY", "i32"), ("mouseInterface", "bool"), ("changeItem", "i32")]

class Session:
    def __init__(self, inv, stand, floor, box, name, chests=True, mouse_item=None, pre=None, world=None, loader=None):
        self.s = CStream()
        if loader: loader(self.s)                     # e.g. load a test .plr instead of new Player()
        else: setup_native(self.s, inv, stand, floor, world)
        self.chests = chests
        sets(self.s, "Terraria.Player+Settings", "CraftFromNearbyChests", "bool", chests)     # vanilla default (Settings..cctor / config.json) is true
        if mouse_item: self.s.setmouse(*mouse_item)
        if pre: pre(self.s)
        self.box, self.name, self.plan, self.prev_left = box, name, [], False
        self.prev_right = False
        self.proj_update = False      # run Main.UpdateWorld_Projectiles between players and items
        self.interact = []            # [(projectile index, "VoidLens" | "MoneyTrough")]: draw-side DrawProjDirect calls
        self.s.dump2("box0", *box)
        self.s.swap("UpdatePlayers"); self.s.rng_state("rng0")
    def tick(self, phase, keys=(), mouse=None, craft_hover=None, inventory_ui=False, extra=None, after_proj=None):
        s = self.s; keys = set(keys)
        right = "MouseRight" in keys
        if self.proj_update:
            # Main.DoUpdate start: BlockInteractionWithProjectiles countdown on the previous frame's mouse state (op 83);
            # then this frame's Main.mouseRight / mouseRightRelease (PlayerInput update)
            s.b += bytes([83])
            s.setf("Main", "mouseRight", "bool", right); s.setf("Main", "mouseRightRelease", "bool", not self.prev_right)
            s.gets("blk", "Terraria.Player", "BlockInteractionWithProjectiles", "i32")
        ntick(s, keys, mouse)
        s.defsnap([("player", a, k) for a, k in PF] + [("Main", "playerInventory", "bool")]); s.snap("p")
        s.callm2("sel", "player", "get_selectedItem", [], ret="i32")
        s.dumpinv("inv"); s.mouseitem("mouse"); s.dump2("box", *self.box); s.rng_state("rng"); s.items("items_p")
        s.pboolat("adj18", "adjTile", 18)
        if extra: extra(s, "x.")
        if self.proj_update:
            s.swap("UpdateProjectiles"); s.callm2("uproj", "maininst", "UpdateWorld_Projectiles", [])
            if after_proj: after_proj(s, "y.")
        s.swap("UpdateItems"); s.callm("ui", "maininst", "UpdateWorld_Items", [])
        left = "MouseLeft" in keys
        # Main.DoDraw, start of every frame: hold-to-repeat acceleration (op 77, IL_01d0-0298), then
        # lastMouseInterface = mouseInterface; mouseInterface = false
        s.b += bytes([77])
        s.setf("player", "mouseInterface", "bool", False)
        if self.proj_update:
            s.setf("Main", "HasInteractableObjectThatIsNotATile", "bool", False)    # DoDraw IL_127f, before DrawProjectiles
        if self.interact:
            # DoDraw: lastMouseInterface = mouseInterface (false: no UI under the cursor in these fixtures);
            # Main.mouseRight / mouseRightRelease from the held button; DrawProjectiles -> DrawProjDirect ->
            # Main.TryInteractingWithVoidLens / TryInteractingWithMoneyTrough(projectile)
            s.setf("player", "lastMouseInterface", "bool", False)
            for idx, kind in self.interact:
                sf2reg(s, "Terraria.Main", "projectile"); regidx(s, idx)
                s.callm2("z.try%d" % idx, "static", "TryInteractingWith" + kind, [("reg", None)], ret="i32", static_type="Terraria.Main")
        if inventory_ui:
            s.callm2("url", "static", "UpdateRecipeList", [], static_type="Terraria.Recipe")
            if craft_hover is not None:
                s.setf("Main", "mouseLeft", "bool", left); s.setf("Main", "mouseLeftRelease", "bool", not self.prev_left)
                s.callm2("hover", "static", "HoverOverCraftingItemButton", [("i32", craft_hover)], static_type="Terraria.Main")
        # Main.DrawInterface layer 26 "Interface Logic 3" (every drawn frame): inventory closed -> player.chest = -1,
        # InGuideCraftMenu/InReforgeMenu off, NewCraftingUI.Close, ItemSlot.ResetInventoryStateCounters
        s.callm2("il3", "static", "DrawInterface_26_InterfaceLogic3", [], static_type="Terraria.Main")
        # Main.DoDraw after DrawInterface (IL_1b56-1ba5): no mouse button held -> stackSplit = 0; then if > 0: stackSplit--
        if not left: s.setf("Main", "stackSplit", "i32", 0)
        s.b += bytes([74])
        s.gets("sdelay", "Terraria.Main", "stackDelay", "i32"); s.gets("sfs", "Terraria.Main", "superFastStack", "i32")
        s.gets("navail", "Terraria.Main", "numAvailableRecipes", "i32"); s.dump_arr("avail", "Terraria.Main", "availableRecipe", "int")
        s.gets("focus", "Terraria.Main", "focusRecipe", "i32"); s.gets("split", "Terraria.Main", "stackSplit", "i32")
        s.mouseitem("mouse_after_draw"); s.dumpinv("inv_after_draw")
        s.items("items_i")
        self.plan.append(dict(phase=phase, keys=sorted(keys), mouse_tile=list(mouse) if mouse else None, craft_hover=craft_hover, inventory_ui=inventory_ui))
        self.prev_left = left; self.prev_right = right
    def run(self):
        res, _ = run_named(self.name, self.s); self.res = res
        rngs = collect_rng(res)
        ticks, cur, box0 = [], None, None
        pending_blk = None
        for tag, v in res:
            if tag == "box0": box0 = cells2(v, *self.box)
            elif tag == "p":
                cur = dict(self.plan[len(ticks)]); cur["player"] = {k: x for k, x in v.items()}
                if pending_blk is not None: cur["blockInteractionWithProjectiles"] = pending_blk; pending_blk = None
            elif tag == "sel": cur["selectedItem"] = v["ret"]
            elif tag in ("inv", "inv_after_draw"): cur[tag] = [(i, a, b, c) for i, (a, b, c) in enumerate(v) if a]
            elif tag in ("mouse", "mouse_after_draw"): cur[tag] = list(v)
            elif tag == "box": cur["box"] = cells2(v, *self.box)
            elif tag == "items_p": cur["items_after_players"] = v
            elif tag == "adj18": cur["adjTile18"] = v
            elif tag == "navail": cur["numAvailableRecipes"] = v
            elif tag == "avail": cur["availableRecipe"] = v[:cur["numAvailableRecipes"]]
            elif tag in ("focus", "split", "sdelay", "sfs"): cur[{"focus": "focusRecipe", "split": "stackSplit", "sdelay": "stackDelay", "sfs": "superFastStack"}[tag]] = v
            elif tag.startswith("x."): cur.setdefault("extra", {})[tag[2:]] = v
            elif tag.startswith("y."): cur.setdefault("after_proj", {})[tag[2:]] = v
            elif tag.startswith("z."): cur.setdefault("draw", {})[tag[2:]] = v["ret"]
            elif tag == "blk": pending_blk = v
            elif tag == "items_i": cur["items_after_items"] = v; ticks.append(cur)
        inext, prev = 0, rngs[0]
        for t, r in zip(ticks, rngs[1:]):
            n, inext = draws_between(inext, prev, r); t["rng_draws_players_stage"] = n; prev = r
        return box0, ticks

def cellstr(c):
    return ("%d@%d,%d%s" % (c["type"], c["frameX"], c["frameY"], "/s%d" % c["slope"] if c["slope"] else "")) if c["active"] else "."

def export(name, note, box, box0, ticks, path):
    out = dict(format="lean4terria-session-v1", source="Terraria 1.4.5.8 TerrariaServer.exe vanilla code in a private Mono host",
               scenario=name, note=note, world="seed42_small.wld copy (sha256 910d73d8...75652)", box=list(box),
               frame_order=__doc__, box_before={"%d,%d" % k: cellstr(c) for k, c in box0.items() if c["active"]}, ticks=[])
    prev = box0
    for i, t in enumerate(ticks, 1):
        p = t["player"]
        changed = {"%d,%d" % k: [cellstr(prev[k]), cellstr(c)] for k, c in t["box"].items() if cellstr(prev[k]) != cellstr(c)}
        out["ticks"].append(dict(t=i, phase=t["phase"], keys=t["keys"], mouse_tile=t["mouse_tile"], craft_hover=t["craft_hover"],
            playerInventory=p["Main.playerInventory"], selectedItem=t["selectedItem"], pos=p["position"], pos_bits=p["position_bits"],
            vel=p["velocity"], direction=p["direction"], tileTarget=[p["tileTargetX"], p["tileTargetY"]], itemAnimation=p["itemAnimation"],
            itemTime=p["itemTime"], controlUseItem=p["controlUseItem"], mouseInterface=p["mouseInterface"], adjTile18=t["adjTile18"],
            inventory=t["inv"], mouseItem=t["mouse"], inventory_after_draw=t["inv_after_draw"], mouseItem_after_draw=t["mouse_after_draw"],
            availableRecipe=t["availableRecipe"], focusRecipe=t["focusRecipe"], stackSplit=t["stackSplit"], stackDelay=t["stackDelay"], superFastStack=t["superFastStack"],
            tiles_changed=changed, world_items_after_players=[(d["slot"], d["type"], d["stack"]) for d in t["items_after_players"]],
            world_items=[(d["slot"], d["type"], d["stack"]) for d in t["items_after_items"]], rng_draws_players_stage=t["rng_draws_players_stage"], **({"extra": t["extra"]} if "extra" in t else {})))
        prev = t["box"]
    json.dump(out, open(path, "w"))
    return out
