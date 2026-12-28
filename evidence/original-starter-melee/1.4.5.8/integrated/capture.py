"""Replay the original player, Green Slime and projectile phases together in a private arena."""
import json
import shutil
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "native"))
from melee_capture import (CX, CY, FLOOR, HERE, L, PX, PY, R, STAND, MeleeSession, arena, hold, ph, tap)
from meleelib import NPC_KINDS, PLAYER_F, npc_fields, npc_reg, regf, regsetf, regval, spawn_npc
from voidlib import wi_reg


def slime_fields(stream, prefix):
    npc_fields(0)(stream, prefix)
    npc_reg(stream, 0)
    regf(stream, "frame")
    regf(stream, "Y")
    regval(stream, prefix + "npc.frameY", "i32")
    if prefix == "P." or prefix == "J.":
        stream.items(prefix + "itemsBeforeMovement")


NPC_KINDS["npc.frameY"] = "i32"
PLAYER_F.extend((("dead", "bool"), ("respawnTimer", "i32")))
DROP_FIELDS = (("position", "vec2"), ("velocity", "vec2"), ("timeSinceItemSpawned", "i32"),
               ("grabDelayTime", "i32"), ("beingGrabbed", "bool"),
               ("playerIndexTheItemIsReservedFor", "i32"))
for slot in range(5):
    for field, kind in DROP_FIELDS:
        NPC_KINDS[f"drop{slot}.{field}"] = kind


class CombatSession(MeleeSession):
    def tick(self, phase, keys=(), mouse_px=None):
        super().tick(phase, keys, mouse_px)
        self.s.items("J.itemsAfter")
        self.s.dumpinv("J.inventoryAfter")
        for slot in range(5):
            for field, kind in DROP_FIELDS:
                wi_reg(self.s, slot)
                regf(self.s, field)
                regval(self.s, f"J.drop{slot}.{field}", kind)


rest = [ph("idle", 8, (), R)]
collect = [ph("collect", 24, {"Right"}, R), ph("idle", 30, (), R)]
aim_right = (CX + 29, CY + 9)
aim_left = (CX - 29, CY + 9)
cases = {
    "shortsword_right": (3507, 29, None, rest + tap(aim_right, 17) + tap(aim_right, 17)),
    "shortsword_left": (3507, -29, None, rest + tap(aim_left, 17)),
    "shortsword_wall": (3507, 45, "wall", rest + tap((CX + 45, CY + 9), 17)),
    "shortsword_kill": (3507, 25, "still", rest + tap(aim_right, 14) * 4 + collect),
    "wooden_sword_close": (24, 34, None, rest + tap(R, 23) + tap(R, 24)),
    "wooden_sword_hold": (24, 32, None, rest + hold(R, 47) + tap(R, 5)),
    "wooden_sword_kill": (24, 30, "still", rest + tap(R, 22) * 3 + collect),
    "wooden_sword_heart": (24, 30, "still_heart", rest + tap(R, 22) * 3 + collect),
    "shortsword_body_coins": (3507, 25, "still_money", rest + tap(aim_right, 14) * 4 + collect),
    "wooden_sword_turn": (24, -34, None, rest + [ph("turn", 3, {"Left"}, L), ph("press", 1, {"MouseLeft"}, L),
                                   ph("turn_during_swing", 6, {"Right"}, R), ph("idle", 16, (), L)]),
    "shortsword_jump": (3507, 32, None, rest + [ph("jump", 1, {"Jump"}, R),
                          ph("jump_attack", 1, {"Jump", "MouseLeft"}, (CX + 34, CY + 12)),
                          ph("idle", 26, (), R)]),
    "contact_right": (3507, 12, "contact", [ph("idle", 46, (), R)]),
    "contact_left": (24, -12, "contact", [ph("idle", 46, (), L)]),
    "contact_edge": (24, -21, "contact", [ph("idle", 12, (), L)]),
    "contact_death": (24, 12, "contact_death", [ph("idle", 8, (), R)]),
}


def capture(name, weapon, offset, variant, phases, baseline=False):
    source_world = Path(HERE) / "source" / "seed42_small.wld"
    world = root / "native-arena-base.wld"
    shutil.copyfile(source_world, world)
    x, y = int(CX + offset), FLOOR * 16

    def pre(stream):
        arena(stream)
        if variant == "still_heart":
            stream.setf("player", "statLife", "i32", 70)
            stream.setf("Main", "ignoreErrors", "bool", False)
        if variant in ("contact", "contact_death"):
            stream.setf("player", "immune", "bool", False)
            stream.setf("player", "immuneTime", "i32", 0)
            if variant == "contact_death":
                stream.setf("player", "statLife", "i32", 4)
        if variant == "wall":
            for yy in range(289, FLOOR):
                stream.tile(dict(x=STAND + 2, y=yy, type=1))
        if baseline:
            return
        held_item = {"still_heart": 58, "still_money": 71}.get(variant, 0)
        if held_item:
            stream.callm2("slimeSpawn", "static", "NewNPC",
                          [("null", None), ("i32", x), ("i32", y), ("i32", -3), ("i32", 0),
                           ("f32", 0.), ("f32", float(held_item)), ("f32", 0.), ("f32", 0.), ("i32", 255)],
                          ret="i32", static_type="Terraria.NPC")
        else:
            spawn_npc(stream, "slimeSpawn", x, y, -3)
        if variant not in ("contact", "contact_death"):
            for field in ("damage", "defDamage"):
                npc_reg(stream, 0)
                regsetf(stream, field, "i32", 0)
        if variant and variant.startswith("still"):
            npc_reg(stream, 0)
            regsetf(stream, "knockBackResist", "f32", 0)
        for field in ("worldSurface", "rockLayer"):
            stream.gets(field, "Terraria.Main", field, "f64")
        stream.gets("dayTime", "Terraria.Main", "dayTime", "bool")

    label = ("combat_baseline_" if baseline else "combat_integration_") + name
    factory = MeleeSession if baseline else CombatSession
    probe = factory([(0, weapon, 1)], STAND, FLOOR, label, pre=pre, world=str(world),
                    proj_slots=(0,), npc=None if baseline else slime_fields)
    for label, n, keys, mouse in phases:
        for _ in range(n):
            probe.tick(label, keys, mouse)
    head, ticks = probe.run()
    if baseline:
        path = root / "cases" / (name + ".json")
        data = json.loads(path.read_text())
        for frame, quiet in zip(data["ticks"], ticks, strict=True):
            frame["player_baseline"] = quiet["P"]["rng_draws"]
        path.write_text(json.dumps(data))
        return
    raw = dict(probe.res)
    assert raw["slimeSpawn"]["ret"] == 0
    data = dict(name=name, weapon=weapon, position=[int(PX), int(PY)], slime=[x, y],
                variant=variant, seed=head["seed"], dayTime=raw["dayTime"], surface=raw["worldSurface"],
                rockLayer=raw["rockLayer"], ticks=ticks)
    (root / "cases" / (name + ".json")).write_text(json.dumps(data))
    print(name, len(ticks), [(i + 1, t["J"]["npc.life"]) for i, t in enumerate(ticks)
                              if i == 0 or t["J"]["npc.life"] != ticks[i - 1]["J"]["npc.life"]], flush=True)


if __name__ == "__main__":
    selected = set(sys.argv[1:]) - {"--baseline-only"}
    for name, case in cases.items():
        if not selected or name in selected:
            if "--baseline-only" not in sys.argv:
                capture(name, *case)
            capture(name, *case, baseline=True)
