"""Capture ordinary Green Slime contact at the native Update_NPCCollision boundary."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parent / "native"))
from melee_capture import CStream, FLOOR, PX, PY, STAND, arena, collect_rng, draws_between, run_named, setup_native
from meleelib import player_reg, regf, regval, spawn_npc

cases = {
    "from_left": (0, -2, 0, 100, 0),
    "from_right": (42, 24, 0, 100, 0),
    "fractional_defense": (42, 24, 7, 120, 0),
    "minimum_damage": (17, 24, 30, 100, 0),
    "exactly_one": (42, 24, 10, 100, 0),
    "fractional_one": (42, 24, 9, 100, 0),
    "right_edge": (42, 31, 0, 100, 0),
    "one_inside": (42, 30, 0, 100, 0),
    "left_edge": (42, -10, 0, 100, 0),
    "center_ties": (8, 11, 0, 100, 0),
    "invulnerable": (42, 24, 0, 100, 28),
}

result = []
for name, (seed, offset, defense, life_max, immunity) in cases.items():
    stream = CStream()
    setup_native(stream, [], STAND, FLOOR, str(root / "native-arena-base.wld"))
    arena(stream)
    spawn_npc(stream, "spawn", int(PX + offset), FLOOR * 16, -3)
    for field, value in (("statLife", life_max), ("statLifeMax", life_max), ("statLifeMax2", life_max),
                         ("statDefense", defense), ("immuneTime", immunity), ("fallStart", 0)):
        stream.setf("player", field, "i32", value)
    stream.setf("player", "immune", "bool", immunity > 0)
    stream.setf("player", "lifeRegenTime", "f32", 67)
    stream.seed(seed)
    stream.rng_state("before")
    stream.callm2("contact", "player", "Update_NPCCollision", [])
    stream.rng_state("after")
    for k, kind in (("statLife", "i32"), ("immuneTime", "i32"), ("immune", "bool"),
                    ("lifeRegenTime", "f32"), ("velocity", "vec2"), ("fallStart", "i32")):
        player_reg(stream)
        regf(stream, k)
        regval(stream, k, kind)
    raw, _ = run_named("contact_boundary_" + name, stream)
    values = dict(raw)
    draws, _ = draws_between(0, *collect_rng(raw))
    observed = {k: values[k] for k in ("statLife", "immuneTime", "immune", "fallStart")}
    observed["velocity"] = [f"0x{b:08x}" for b in values["velocity"]]
    observed["lifeRegenTime"] = f"0x{values['lifeRegenTime']:08x}"
    result.append(dict(name=name, seed=seed, defense=defense, life=life_max, immunity=immunity,
                       player=[int(PX), int(PY)], slime=[int(PX + offset), FLOOR * 16],
                       draws=draws, observed=observed))
    print(name, observed, draws, flush=True)
(root / "contact-boundary.json").write_text(json.dumps(result, indent=2))
