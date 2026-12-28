#!/usr/bin/env python3
"""Negative-control mutants for Lean4Terria/OriginalStarterMelee.lean: literal (old -> new) replacements, each changing
one vanilla detail.   usage: mutate.py <index> <src> <dst>  (exit 2 if the replacement does not apply);  mutate.py count"""
import sys
MUT = [
    ("rotation constant 3.5 -> 3.4", "* f32 (-u.direction) * 3.5 - dir * 0.3", "* f32 (-u.direction) * 3.4 - dir * 0.3"),
    ("late swing hitbox width x1.4 -> x1.5", "r := { r with w := truncF (r.w.toFloat * 1.4) }", "r := { r with w := truncF (r.w.toFloat * 1.5) }"),
    ("stab killed at ai[0] >= 15", "let killed := !(s.ai0 < 16)", "let killed := !(s.ai0 < 15)"),
    ("knockback lift 0.75 -> 0.7", "-k * 0.75 * n.knockBackResist", "-k * 0.7 * n.knockBackResist"),
    ("CombatText one draw fewer", "  let (_, rng) := rng.next 0 1\n  let (_, rng) := rng.next 0 1\n", "  let (_, rng) := rng.next 0 1\n"),
    ("DamageVar range -14..15", "let (k, rng) := rng.next (-15) 16", "let (k, rng) := rng.next (-14) 16"),
    ("stab line 6 -> 4 velocities", "(s.center + scaleV s.velocity 6) 10", "(s.center + scaleV s.velocity 4) 10"),
    ("stab centred at ai[0] instead of ai[0]-1", "scaleV s.velocity (s.ai0 - 1)", "scaleV s.velocity s.ai0"),
    ("attackCD x0.33 -> x0.5", "(u.itemAnimationMax.toFloat * 0.33)", "(u.itemAnimationMax.toFloat * 0.5)"),
    ("itemTime stops at 1", "if u.itemTime > 0 then u := { u with itemTime := u.itemTime - 1 }", "if u.itemTime > 1 then u := { u with itemTime := u.itemTime - 1 }"),
    ("no crit doubling", "(taken * (if crit then 2 else 1))", "(taken * (if crit then 1 else 1))"),
    ("stab extra draws 2 -> 1", "s.knockBack s.direction 2 rng", "s.knockBack s.direction 1 rng"),
    ("defense halving -> full", "n.defense.toFloat * 0.5", "n.defense.toFloat * 1.0"),
    ("swing start skips releaseUseItem", "controlUseItem && u.releaseUseItem && u.itemAnimation == 0", "controlUseItem && u.itemAnimation == 0"),
    ("rapier arm stretch threshold 0.33 -> 0.4", "progress > 0.33 && progress ≤ 0.66", "progress > 0.4 && progress ≤ 0.66"),
    ("ChangeDir does not mirror itemLocation", "itemLocation := { u.itemLocation with x := cx + (cx - u.itemLocation.x) }", "itemLocation := u.itemLocation"),
    ("line of sight ignored for the stab", "if !n.noTileCollide && !sees then continue", "if false && !sees then continue"),
]
if sys.argv[1] == "count": print(len(MUT)); sys.exit(0)
i = int(sys.argv[1]); name, old, new = MUT[i]
src = open(sys.argv[2]).read()
if src.count(old) != 1: print(name); sys.exit(2)
open(sys.argv[3], "w").write(src.replace(old, new)); print(name)
