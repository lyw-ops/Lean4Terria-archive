"""Read the original gel appearance before pickup, in inventory, and by default."""
from capture import CStream, FLOOR, STAND, arena, root, run_named, sample, setup_native
from meleelib import player_reg, regf, regidx, regstr
from voidlib import wi_reg


def read_inventory_color(stream, slot, label):
    player_reg(stream)
    regf(stream, "inventory")
    regidx(stream, slot)
    regf(stream, "color")
    regstr(stream, label)


stream = CStream()
setup_native(stream, [(0, 24, 1), (1, 23, 1)], STAND, FLOOR,
             str(root.parent / "native-arena-base.wld"))
arena(stream)
read_inventory_color(stream, 1, "defaultGel")
stream.setinv(1, 0, 0)
sample(stream, 0, "gelColor", 42, -1, 100, 20, 6, "check", True)
wi_reg(stream, 0)
stream.callm2("color", "reg", "get_color", [], ret="reg")
regstr(stream, "groundGel")
wi_reg(stream, 0)
stream.callm2("picked", "player", "PickupItem", [("reg", None)])
read_inventory_color(stream, 49, "inventoryGel")
stream.dumpinv("after")
raw, _ = run_named("gel_color_pickup", stream)
result = dict(raw)
for label in ("defaultGel", "groundGel", "inventoryGel"):
    print(label, result[label]["ret"])
print("Pickup slot", result["after"][49])
assert result["after"][49][0] == 23
assert result["groundGel"]["ret"] == result["inventoryGel"]["ret"]
