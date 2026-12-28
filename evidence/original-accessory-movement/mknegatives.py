"""Convert negatives.py's MUTANTS table (single textual edits of OriginalAccessoryMovement.lean) into the leafkit
negatives.json (old/new + kind + why).  Output: negatives.json.  No build, no replay."""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from negatives import MUTANTS   # noqa: E402  (module-level code only defines the table and helpers)

FAMILY_KIND = {"jumpheight": "constant float", "doublejump": "state flag", "jump": "branch", "boost": "constant arith",
               "dash": "constant", "wall": "boundary", "equip": "table constant", "frame": "flag state",
               "finish": "float boundary", "fall": "callee state"}
KIND = {
 "refresh-autojump-dropped": "branch flag", "air-clear-dropped": "state", "extra-jump-priority": "order",
 "wallslide-epsilon": "float epsilon", "conveyor-round-trip-dropped": "float rounding", "resize-round-trip-dropped": "float rounding",
 "conveyor-gfx-threshold-3": "boundary float compare", "gfx-offset-clamp-30": "boundary constant", "ceiling-stop-0.02": "constant",
 "velocity-clamp-16": "float arith", "release-flags-swapped": "flag order", "refresh-assigns": "state",
 "fall-ignores-horseshoe": "callee flag", "wall-upper-tile-dropped": "branch", "dash-wall-halving-dropped": "branch",
 "hold-jump-speed": "float arith", "sandstorm-turn-lock": "flag", "cancel-visuals-dropped": "branch state",
}
WHY = {
 "refresh-autojump-dropped": "equivalent: ResetEffects clears justJumped and the jump block sets it only under sliding || vy == 0 (leaf.json equivalent)",
 "wallslide-epsilon": "equivalent: -g + 1E-05f and -g + nextafter(1E-05f) are bit-identical for every float32 g in [0.0625,1) (leaf.json equivalent)",
 "ceiling-stop-0.02": "unreachable in scope: the 0.01 stop needs Collision.up at Update IL_8d5d, which SlopeCollision's final TileCollision clears unless a slope tile is involved (leaf.json holes)",
 "gfx-offset-clamp-30": "the +-32 gfxOffY clamp acts only above 32 after easing: start-9 cases inject gfxOffY beyond +-34",
 "conveyor-gfx-threshold-3": "needs 2 < |gfxOffY| <= 3 at IL_8c80 with y just below 2^10: start-9 cases (injected gfxOffY ~3.x, hitbox top 1018..1023.5)",
 "wall-upper-tile-dropped": "wall-slide at a short wall's top edge (scenario 7)",
}
out = []
for name, fam, module, old, new, occ in MUTANTS:
    out.append({"name": name, "kind": KIND.get(name, FAMILY_KIND[fam]), "why": WHY.get(name, f"family {fam}"), "old": old, "new": new,
                **({"module": module} if module != "Lean4Terria.OriginalAccessoryMovement" else {})})
(HERE / "negatives.json").write_text(json.dumps({"mutants": out}, indent=1, ensure_ascii=False) + "\n")
print(len(out), "mutants")
