"""Guide-crafting capture helpers on top of the guide-dialogue capture (guide_capture.py)."""
import struct
from guide_capture import *          # build, hover, state, place_player, player_reg, npc_reg, regf, regval, sf2reg, ...
from craftlib import sets, regidx
from meleelib import reg2sf

MAIN = "Terraria.Main"
SLOTS = "Terraria.UI.ItemSlot"

def sf2arr(s, aqtype, field, idx):
    """op 86: ((Array)L_REG).SetValue(static field, idx)"""
    s.b += bytes([86]) + bstr(aqtype + ", TerrariaServer") + bstr(field) + struct.pack("<i", idx)

def item_fields(s, tag, reg_fn):
    for f in ("type", "stack", "prefix", "favorited"):
        reg_fn(); regf(s, f); regval(s, "%s.%s" % (tag, f), "u8" if f == "prefix" else "bool" if f == "favorited" else "i32")

def guide_item(s, tag): item_fields(s, tag, lambda: sf2reg(s, MAIN, "guideItem"))
def mouse_item(s, tag): item_fields(s, tag, lambda: sf2reg(s, MAIN, "mouseItem"))
def inv_item(s, tag, k): item_fields(s, tag, lambda: (player_reg(s), regf(s, "inventory"), regidx(s, k)))

def mouse(s, left=False, left_release=True, right=False, right_release=True, shift=False):
    s.setf("Main", "mouseLeft", "bool", left); s.setf("Main", "mouseLeftRelease", "bool", left_release)
    s.setf("Main", "mouseRight", "bool", right); s.setf("Main", "mouseRightRelease", "bool", right_release)
    sets(s, SLOTS, "ShiftForcedOn", "bool", shift)
    s.setf("Main", "cursorOverride", "i32", -1)

def handle_guide_slot(s, tag):
    """what NewCraftingUI.DrawChildren / Main.DrawInventory run for the slot: ItemSlot.Handle(ref Main.guideItem, 7, true)
    = singleSlotArray[0] = guideItem; Handle(singleSlotArray, 7, 0, true); guideItem = singleSlotArray[0]"""
    sf2reg(s, SLOTS, "singleSlotArray"); sf2arr(s, MAIN, "guideItem", 0)
    sf2reg(s, SLOTS, "singleSlotArray")
    s.callm2(tag, "static", "Handle", [("reg", None), ("i32", 7), ("i32", 0), ("bool", True)], static_type=SLOTS)
    sf2reg(s, SLOTS, "singleSlotArray"); regidx(s, 0); reg2sf(s, MAIN, "guideItem")

def handle_inventory_slot(s, tag, k):
    """Main.DrawInventory: ItemSlot.Handle(player.inventory, 0, k, true)"""
    player_reg(s); regf(s, "inventory")
    s.callm2(tag, "static", "Handle", [("reg", None), ("i32", 0), ("i32", k), ("bool", True)], static_type=SLOTS)

def recipes(s, tag):
    s.gets(tag + ".num", MAIN, "numAvailableRecipes", "i32")
    s.gets(tag + ".focus", MAIN, "focusRecipe", "i32")
    s.dump_arr(tag + ".avail", MAIN, "availableRecipe", "int")

def menu_state(s, tag):
    for f, k in (("InGuideCraftMenu", "bool"), ("playerInventory", "bool"), ("PipsCurrentPage", "i32"), ("PipsUseGrid", "bool"),
                 ("npcChatCornerItem", "i32"), ("stackSplit", "i32"), ("_preventCraftingBecauseClickWasUsedToChangeFocusedRecipe", "bool"),
                 ("cursorOverride", "i32"), ("focusRecipe", "i32"), ("numAvailableRecipes", "i32"), ("InReforgeMenu", "bool")):
        s.gets("%s.%s" % (tag, f), MAIN, f, k)
    sf2reg(s, MAIN, "npcChatText"); regstr(s, tag + ".text")
    player_reg(s); s.callm2(tag + ".talkNPC", "reg", "get_talkNPC", [], ret="i32")
