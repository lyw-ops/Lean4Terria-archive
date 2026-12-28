#!/usr/bin/env python3
"""Negative controls: each one breaks a single branch of a private copy of OriginalWaterfallDraw.lean
(namespace renamed) and builds a self-contained replay file controls/<name>.lean = broken module + Replay.lean body.
run_replay.sh then must report differences for it.  usage: controls.py -> writes controls/*.lean"""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "..", "..", "Lean4Terria", "OriginalWaterfallDraw.lean")
CONTROLS = {
    # the turn counter flip at IL_0875 (direction reverses after the second turn) removed
    "no_turn_flip": ("    if turns ≥ 2 then dir := -dir; dx := -dx\n", "    pure ()\n"),
    # half-brick spill threshold `liquid > 160` (IL_020e) moved to `>= 160`
    "lip_160": ("if (l.liquid > 160 || r.liquid > 160)", "if (l.liquid ≥ 160 || r.liquid ≥ 160)"),
    # the even mask of the rain liquid cut (IL_051f `& 254`) dropped. (Moving the `cut >= 15` stop to 16 is no
    # control: the mask makes every cut even, so both thresholds behave the same.)
    "rain_no_mask": ("let cut : Int := ((trunc (16 * (i2f t.liquid.toNat / 255))).toNat &&& 254 : Nat)",
                     "let cut : Int := ((trunc (16 * (i2f t.liquid.toNat / 255))).toNat : Nat)"),
}
os.makedirs(os.path.join(HERE, "controls"), exist_ok=True)
mod = open(SRC).read()
rep = open(os.path.join(HERE, "Replay.lean")).read()
mod_body = mod.replace("import Lean4Terria.OriginalCollision\n", "")
mod_body = mod_body.replace("namespace Lean4Terria.OriginalWaterfallDraw", "namespace Lean4Terria.WaterfallBroken").replace(
    "end Lean4Terria.OriginalWaterfallDraw", "end Lean4Terria.WaterfallBroken")
rep_body = rep.replace("import Std.Data.HashMap\nimport Lean4Terria.OriginalWaterfallDraw\n", "").replace(
    "open Lean4Terria Lean4Terria.OriginalWaterfallDraw", "open Lean4Terria Lean4Terria.WaterfallBroken")
for name, (a, b) in CONTROLS.items():
    assert mod_body.count(a) == 1, (name, mod_body.count(a))
    text = "import Std.Data.HashMap\nimport Lean4Terria.OriginalCollision\n" + mod_body.replace(a, b) + "\n" + rep_body
    open(os.path.join(HERE, "controls", name + ".lean"), "w").write(text)
    print("control", name)
