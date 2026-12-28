"""Builds negatives.json (python3 make_negatives.py). Each mutant: `old` appears exactly once in the formal source."""
import json, sys
SRC = open("../../Lean4Terria/OriginalNpcAiStyle64.lean").read()
M = []
def m(name, kind, why, old, new):
    M.append({"name": name, "kind": kind, "why": why, "old": old, "new": new})

# ---- float: NaN compare semantics, constants, rounding ----
m("nan-gt-unordered", "NaN compare float", "C# `a > b` is false on NaN; the IL .un skip sense taken as the body sense",
  "def gt (a b : Float32) : Bool := Float32.lt b a", "def gt (a b : Float32) : Bool := !(Float32.le a b)")
m("nan-lt-unordered", "NaN compare float", "same for `a < b`",
  "def lt (a b : Float32) : Bool := Float32.lt a b", "def lt (a b : Float32) : Bool := !(Float32.le b a)")
m("nan-le-unordered", "NaN compare float", "`a <= b` true on NaN (bgt.un skip read as the body sense)",
  "def le (a b : Float32) : Bool := Float32.le a b", "def le (a b : Float32) : Bool := !(Float32.lt b a)")
m("nan-eq-unordered", "NaN compare float", "`a == b` true on NaN (bne.un skip read as the body sense): ai[3] = NaN must not re-roll the scale",
  "def eq (a b : Float32) : Bool := Float32.beq a b", "def eq (a b : Float32) : Bool := !(Float32.beq a b) || a.isNaN")
m("const-k001-ulp", "float constant", "0.01f off by one ulp (every random scale / timer step)",
  "def k001 : Float32 := Float32.ofBits 0x3C23D70A", "def k001 : Float32 := Float32.ofBits 0x3C23D70B")
m("const-k09-ulp", "float constant", "0.9f (bounce damping) off by one ulp",
  "def k09 : Float32 := Float32.ofBits 0x3F666666", "def k09 : Float32 := Float32.ofBits 0x3F666667")
m("const-k03-ulp", "float constant", "0.3f (Faeling rotation factor) off by one ulp",
  "def k03 : Float32 := Float32.ofBits 0x3E99999A", "def k03 : Float32 := Float32.ofBits 0x3E999999")
m("const-kLb1-ulp", "float constant", "Lightning Bug green glow 0.21374999f off by one ulp",
  "def kLb1 : Float32 := Float32.ofBits 0x3E5AE147", "def kLb1 : Float32 := Float32.ofBits 0x3E5AE148")
m("const-kLv1-ulp", "float constant", "Lavafly green glow 0.105000004f off by one ulp",
  "def kLv1 : Float32 := Float32.ofBits 0x3DD70A3E", "def kLv1 : Float32 := Float32.ofBits 0x3DD70A3D")
m("const-kFf2-ulp", "float constant", "Firefly blue glow 0.0615f off by one ulp",
  "def kFf2 : Float32 := Float32.ofBits 0x3D7BE76D", "def kFf2 : Float32 := Float32.ofBits 0x3D7BE76E")
m("const-k79-eighty", "constant arith", "the velocity ease uses 79/80; 80/80 never eases",
  "def k79 : Float32 := Float32.ofBits 0x429E0000", "def k79 : Float32 := Float32.ofBits 0x42A00000")
m("const-kNeg02-ulp", "float constant", "-0.2f (wall bounce) off by one ulp",
  "def kNeg02 : Float32 := Float32.ofBits 0xBE4CCCCD", "def kNeg02 : Float32 := Float32.ofBits 0xBE4CCCCE")
m("float-sqrt-single", "float arith", "Math.Sqrt is the double square root rounded to float; a float-precision sqrt differs in rare ulps",
  "def sqrt32 (x : Float32) : Float32 := (Float.sqrt x.toFloat).toFloat32", "def sqrt32 (x : Float32) : Float32 := Float32.sqrt x")
m("float-normalize-axis", "float arith", "Vector2.Normalize multiplies y by the reciprocal as well",
  "  (x * v, y * v)", "  (x * v, y / sqrt32 (x * x + y * y))")
m("float-recip-div", "float arith", "vector / count is a true division; a reciprocal multiply differs in ulps",
  "        let dx := (vx / count) * kTwo\n        let dy := (vy / count) * kTwo", "        let dx := (vx * (kOne / count)) * kTwo\n        let dy := (vy * (kOne / count)) * kTwo")
m("float-ease-order", "float arith order", "(v*79 + target)/80 evaluated as v*79 + target/80",
  "velX := (s.velX * k79 + num) / k80, velY := (s.velY * k79 + num2) / k80", "velX := s.velX * k79 + num / k80, velY := s.velY * k79 + num2 / k80")

# ---- boundary / compare ----
m("boundary-le-timer", "boundary compare", "wander timer test `localAI[0] <= 0` read as `< 0` (the timer reaches exactly 0)",
  "    if le s.localAI0 kZero then\n      s ← c.targetClosest true s", "    if lt s.localAI0 kZero then\n      s ← c.targetClosest true s")
m("boundary-far-700", "boundary compare", "far-start test `> 700 px` read as `>= 700`",
  "if gt num3 k700 && eq s.localAI3 kZero then", "if ge num3 k700 && eq s.localAI3 kZero then")
m("boundary-far-1000", "boundary compare", "`> 1000 px` read as `>= 1000`",
  "        if gt num3 k1000 then", "        if ge num3 k1000 then")
m("boundary-far-850", "boundary compare", "`> 850 px` read as `>= 850`",
  "        else if gt num3 k850 then", "        else if ge num3 k850 then")
m("boundary-above-player", "boundary compare", "`position.Y > player.Y - 100` read as `>=`",
  "        if gt s.posY (tgt.posY - k100) then", "        if ge s.posY (tgt.posY - k100) then")
m("boundary-glow-gt3", "boundary compare", "glow starts while `localAI[2] > 3`; read as `>= 3`",
  "      if gt s.localAI2 kThree then\n        if s.type == 358", "      if ge s.localAI2 kThree then\n        if s.type == 358")
m("boundary-timer1", "boundary compare", "`localAI[1] > 0` cooldown read as `>= 0` (Faeling)",
  "    if gt s.localAI1 kZero then\n      s := { s with localAI1 := s.localAI1 - kOne }\n    else if flag then", "    if ge s.localAI1 kZero then\n      s := { s with localAI1 := s.localAI1 - kOne }\n    else if flag then")
m("boundary-edge-left", "boundary compare", "left map edge `tx < 40` read as `<= 40`",
  "    if tx < 40 then", "    if tx <= 40 then")
m("boundary-edge-right", "boundary compare", "right map edge `tx > maxTilesX - 40` read as `>=`",
  "    else if tx > mtx - 40 then", "    else if tx >= mtx - 40 then")
m("boundary-edge-top", "boundary compare", "top map edge `ty < 40` read as `<= 40`",
  "    if ty < 40 then", "    if ty <= 40 then")
m("boundary-edge-bottom", "boundary compare", "bottom map edge `ty > maxTilesY - 40` read as `>=`",
  "    else if ty > mty - 40 then", "    else if ty >= mty - 40 then")
m("boundary-scan-100", "boundary compare", "hostile NPC range `<= 100` read as `< 100`",
  "le (rectDistance o.body me.1 me.2) k100", "lt (rectDistance o.body me.1 me.2) k100")
m("boundary-scan-150", "boundary compare", "player range `<= 150` read as `< 150`",
  "le (rectDistance p me.1 me.2) k150", "lt (rectDistance p me.1 me.2) k150")
m("state-speed-cap-x", "state", "the speed limit rescales both components, not only x",
  "            s := { s with velX := nx * kEight, velY := ny * kEight }", "            s := { s with velX := nx * kEight }")

# ---- branch ----
m("branch-flag2", "branch", "no solid tile within 30 rows above: flip only when none was found",
  "    if !flag2 then", "    if flag2 then")
m("branch-liquid", "branch", "liquid below counts as an obstacle",
  "if (t.nactive && solid) || t.liquid > 0 then", "if (t.nactive && solid) then")
m("branch-solid", "branch", "a tile is solid only if tileSolid says so (a platform / torch is not)",
  "if (t.nactive && solid) || t.liquid > 0 then", "if t.nactive || t.liquid > 0 then")
m("branch-day-arm", "branch", "the glow is armed at night or deep underground (`!day ||`), not by day",
  "      if !day || Float.lt (ws + 10.0) (s.posY / k16).toFloat then", "      if day || Float.lt (ws + 10.0) (s.posY / k16).toFloat then")
m("branch-netmode", "branch", "a client (netMode 1) does not run the wander block",
  "  if (← c.netMode) != 1 then", "  if (← c.netMode) != 2 then")
m("branch-rotation-type", "branch", "only the Faeling rotates with its velocity",
  "  if s.type == 677 then s := { s with rotation := s.velX * k03 }", "  if s.type == 654 then s := { s with rotation := s.velX * k03 }")
m("branch-faeling-type", "branch", "map-edge push and scan belong to type 677",
  "  if s.type == 677 then\n    -- Faeling: stay inside", "  if s.type == 654 then\n    -- Faeling: stay inside")
m("branch-scan-damage", "branch", "only NPCs with damage > 0 count (critters, including the Faeling itself, do not)",
  "o.damage > 0 &&", "o.damage > -1 &&")
m("branch-scan-friendly", "branch", "friendly NPCs (town NPCs have damage) are ignored",
  " && !o.friendly &&", " &&")
m("branch-scan-active", "branch", "inactive NPC slots are ignored",
  "if o.body.active && o.damage > 0", "if o.damage > 0")
m("branch-player-active", "branch", "inactive players are ignored",
  "if p.active && le (rectDistance p me.1 me.2) k150 then", "if le (rectDistance p me.1 me.2) k150 then")
m("branch-collide-x", "branch", "wall hit flips the drift away from the wall (sign by velocity.X)",
  "    if lt s.velX kZero then num := abs32 num\n    else num := -(abs32 num)", "    if lt s.velX kZero then num := -(abs32 num)\n    else num := abs32 num")
m("branch-glow-type", "branch", "Lightning Bug and Lavafly have their own glow colours",
  "        if s.type == 358 then c.addLight", "        if s.type == 355 then c.addLight")

# ---- order / state / flag / callee / constant ----
m("order-draw-swap", "order", "the two near-drift draws taken in the other order (x and y components)",
  "        let (r2, r2') := rng.next (-100) 101\n        rng := r2'\n        let (r3, r3') := rng.next (-100) 101\n        rng := r3'\n        let num9 : Int32 := Int32.ofInt r2\n        let num10 : Int32 := Int32.ofInt r3",
  "        let (r2, r2') := rng.next (-100) 101\n        rng := r2'\n        let (r3, r3') := rng.next (-100) 101\n        rng := r3'\n        let num9 : Int32 := Int32.ofInt r3\n        let num10 : Int32 := Int32.ofInt r2")
m("order-target-after-draw", "order", "TargetClosest runs before the timer draw (it draws nothing, but the target feeds the distance test)",
  "      s ← c.targetClosest true s\n      let (r, r') := rng.next 60 180\n      rng := r'\n      s := { s with localAI0 := Float32.ofInt r }\n      let me", "      let (r, r') := rng.next 60 180\n      rng := r'\n      s := { s with localAI0 := Float32.ofInt r }\n      let me")
m("state-netupdate", "state", "the drift change flags a network update",
  "      s := { s with netUpdate := true }\n  s := { s with scale := s.ai3 }", "      s := { s with netUpdate := false }\n  s := { s with scale := s.ai3 }")
m("state-scale", "state", "scale mirrors ai[3] every call",
  "  s := { s with scale := s.ai3 }", "  s := { s with scale := kOne }")
m("state-scan-netupdate", "state", "the Faeling's avoidance flags a network update",
  "        s := { s with localAI0 := kTen, netUpdate := true }", "        s := { s with localAI0 := kTen }")
m("state-scan-cooldown", "state", "the avoidance scan re-arms with 15 frames",
  "      s := { s with localAI1 := kFifteen }", "      s := { s with localAI1 := kTen }")
m("flag-edge-clear", "flag", "pushing back from the left edge cancels the scan",
  "      if gt num kThree then num := kThree\n      flag := false", "      if gt num kThree then num := kThree")
m("flag-top-clear", "flag", "pushing down from the top edge cancels the scan",
  "      if gt num2 kThree then s := { s with velY := kThree }\n      flag := false", "      if gt num2 kThree then s := { s with velY := kThree }")
m("state-top-velocity", "state", "the top-edge push caps velocity.Y (not the drift target) at 3 — an original quirk",
  "if gt num2 kThree then s := { s with velY := kThree }", "if gt num2 kThree then num2 := kThree")
m("callee-face", "callee", "TargetClosest(true): the critter turns to face its target",
  "      s ← c.targetClosest true s\n      let (r, r') := rng.next 60 180", "      s ← c.targetClosest false s\n      let (r, r') := rng.next 60 180")
m("callee-light-args", "callee", "AddLight(i, j, r, g, b): green and blue swapped for the Lightning Bug",
  "(kLb0 * s.scale) (kLb1 * s.scale) (kLb2 * s.scale)", "(kLb0 * s.scale) (kLb2 * s.scale) (kLb1 * s.scale)")
m("callee-light-tile", "callee", "AddLight tile coordinates come from the centre (x / 16)",
  "      let tx : Int32 := me.1.toInt32 / 16\n      let ty : Int32 := me.2.toInt32 / 16\n      if gt s.localAI2 kThree then", "      let tx : Int32 := s.posX.toInt32 / 16\n      let ty : Int32 := me.2.toInt32 / 16\n      if gt s.localAI2 kThree then")
m("constant-draw-range", "constant", "near drift draws Next(5, 151)",
  "rng.next 5 151", "rng.next 5 150")
m("constant-timer-range", "constant", "glow timer draws Next(10, 30)",
  "rng.next 10 30", "rng.next 10 31")
m("constant-scale-range", "constant", "scale is Next(75, 111) * 0.01",
  "rng.next 75 111", "rng.next 75 110")
m("constant-loop-up", "constant", "open-space check looks 30 rows down",
  "    for k in [0:30] do", "    for k in [0:29] do")
m("constant-loop-down", "constant", "obstacle check looks 4 rows down",
  "    for k in [0:4] do", "    for k in [0:3] do")
m("constant-npc-loop", "constant", "player loop covers slots 0..254",
  "  for j in [0:255] do", "  for j in [0:254] do")
m("constant-inworld-fluff", "constant", "InWorld(x, y, 2)",
  "inWorld mtx mty tx y 2 then\n        let t ← c.tile tx y\n        let solid", "inWorld mtx mty tx y 1 then\n        let t ← c.tile tx y\n        let solid")
m("arith-shr-vs-div", "arith", "the Faeling uses ToTileCoordinates (>> 4); the glow code divides by 16 — differ for negative coordinates",
  "    let tx : Int32 := me.1.toInt32 >>> 4", "    let tx : Int32 := me.1.toInt32 / 16")
m("arith-int-mul", "arith", "the far drift multiplies direction by the draw",
  "let num5 : Int32 := s.direction * Int32.ofInt r3", "let num5 : Int32 := Int32.ofInt r3")
m("arith-dirfrom", "arith order", "DirectionFrom(other) points away from other: Normalize(self - other)",
  "  normalize (self.1 - other.1) (self.2 - other.2)", "  normalize (other.1 - self.1) (other.2 - self.2)")
m("arith-direction", "arith", "direction follows the sign of velocity.X",
  "  if lt s.velX kZero then s := { s with direction := -1 }", "  if lt s.velX kZero then s := { s with direction := 1 }")

bad = [x["name"] for x in M if SRC.count(x["old"]) != 1]
if bad:
    print("old not unique/missing:", bad); sys.exit(1)
only = sys.argv[1:]
json.dump({"_plan": "tier float: >=15 controls over >=5 categories incl. float>=2", "mutants": M}, open("negatives.json", "w"), indent=1)
print(len(M), "mutants")
