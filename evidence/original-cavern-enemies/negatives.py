"""Compiled negative controls for OriginalCavernEnemies.lean.

Each mutant replaces exactly one occurrence of `old` by `new` in the REAL formal source, in its own
mirror tree `controls/<run>/<name>/Lean4Terria/<Module>.lean`, is built through the whole private
Lean -> C -> object -> response file -> link pipeline (build.py, own LEAN_PATH, closure
recompiled, frozen released dependencies) and then run. Every mutant runs ReplayCavern on each native corpus (comma-separated); detected if any run fails. A build failure
is recorded and never counted. Every attempt is appended to negative-attempts.ndjson.

    python3 -I negatives.py RUN CORPUS[,CORPUS|ARG|ARG…] [JOBS] [NAME_FILTER|-] [bat|granite]
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib, json, subprocess, sys, time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build as builder  # noqa: E402

SPAWN, LUCK = "Lean4Terria.OriginalForestSpawn", "Lean4Terria.OriginalLuck"

MUTANTS = [
    ('bounce-x-factor', 'Lean4Terria.OriginalCavernEnemies', 'wall bounce keeps half speed positive', '    let mut vx := n.oldVelocity.x * -0.5\n', '    let mut vx := n.oldVelocity.x * 0.5\n'),
    ('bounce-x-min', 'Lean4Terria.OriginalCavernEnemies', 'wall bounce minimum 1', '    if n.direction == -1 && vx > 0 && vx < 2 then vx := 2\n', '    if n.direction == -1 && vx > 0 && vx < 1 then vx := 1\n'),
    ('bounce-y-min', 'Lean4Terria.OriginalCavernEnemies', 'floor bounce minimum 0.5', '    if vy > 0 && vy < 1 then vy := 1\n', '    if vy > 0 && vy < 0.5 then vy := 0.5\n'),
    ('steer-once', 'Lean4Terria.OriginalCavernEnemies', 'steering applied once', '  n := steer n\n  n := steer n\n', '  n := steer n\n'),
    ('steer-x-accel', 'Lean4Terria.OriginalCavernEnemies', 'horizontal accel 0.12', '    vx := vx - 0.1\n    if vx > 4 then vx := vx - 0.1', '    vx := vx - 0.12\n    if vx > 4 then vx := vx - 0.1'),
    ('steer-x-cap', 'Lean4Terria.OriginalCavernEnemies', 'horizontal cap 3.5', '    if vx < -4 then vx := -4\n', '    if vx < -3.5 then vx := -3.5\n'),
    ('steer-x-sign', 'Lean4Terria.OriginalCavernEnemies', 'opposite drift subtracts', '    else if vx > 0 then vx := vx + 0.05\n', '    else if vx > 0 then vx := vx - 0.05\n'),
    ('steer-y-cap', 'Lean4Terria.OriginalCavernEnemies', 'vertical cap 2', '    if vy > 1.5 then vy := 1.5\n', '    if vy > 2 then vy := 2\n'),
    ('steer-y-accel', 'Lean4Terria.OriginalCavernEnemies', 'vertical accel 0.05', '    vy := vy + 0.04\n', '    vy := vy + 0.05\n'),
    ('erratic-200', 'Lean4Terria.OriginalCavernEnemies', 'erratic after 100', '  if n.ai1 > 200 then\n', '  if n.ai1 > 100 then\n'),
    ('erratic-los-ignored', 'Lean4Terria.OriginalCavernEnemies', 'line of sight never resets', '    if !targetWet && canHit grid n.position n.width n.height p.position p.width p.height then\n      n := { n with ai1 := 0 }\n', ''),
    ('erratic-1000', 'Lean4Terria.OriginalCavernEnemies', 'reset after 500', '    if n.ai1 > 1000 then n := { n with ai1 := 0 }', '    if n.ai1 > 500 then n := { n with ai1 := 0 }'),
    ('erratic-y-step', 'Lean4Terria.OriginalCavernEnemies', 'erratic vertical 0.2', '      if n.velocity.y < 1.5 then n := { n with velocity.y := n.velocity.y + 0.1 }', '      if n.velocity.y < 1.5 then n := { n with velocity.y := n.velocity.y + 0.2 }'),
    ('erratic-x-window', 'Lean4Terria.OriginalCavernEnemies', 'erratic window 100', '    if n.ai2 < -150 || n.ai2 > 150 then', '    if n.ai2 < -100 || n.ai2 > 100 then'),
    ('erratic-wrap', 'Lean4Terria.OriginalCavernEnemies', 'ai2 wraps at 200', '    if n.ai2 > 300 then n := { n with ai2 := -300 }', '    if n.ai2 > 200 then n := { n with ai2 := -200 }'),
    ('frame-period-5', 'Lean4Terria.OriginalCavernEnemies', 'frame every 5 updates', '  if n.frameCounter ≥ 6 then n := { n with frameY := n.frameY + frameHeight, frameCounter := 0 }', '  if n.frameCounter ≥ 5 then n := { n with frameY := n.frameY + frameHeight, frameCounter := 0 }'),
    ('frame-all-five', 'Lean4Terria.OriginalCavernEnemies', 'all five frames cycle', '  if n.frameY ≥ frameHeight * (frameCount - 1) then n := { n with frameY := 0 }', '  if n.frameY ≥ frameHeight * frameCount then n := { n with frameY := 0 }'),
    ('rotation-0.08', 'Lean4Terria.OriginalCavernEnemies', 'rotation 0.08 vx', '  n := { n with rotation := n.velocity.x * 0.1, frameCounter := n.frameCounter + 1 }', '  n := { n with rotation := n.velocity.x * 0.08, frameCounter := n.frameCounter + 1 }'),
    ('platforms-solid', 'Lean4Terria.OriginalCavernEnemies', 'platforms block the bat', '  n := updateCollision world.grid gravity true n\n', '  n := updateCollision world.grid gravity false n\n'),
    ('no-small-x-clear', 'Lean4Terria.OriginalCavernEnemies', 'small horizontal speed kept', '  if n.velocity.x.toFloat < 0.005 && n.velocity.x.toFloat > -0.005 then n := { n with velocity.x := 0 }\n  n := updateCollision world.grid gravity true n\n', '  n := updateCollision world.grid gravity true n\n'),
    ('stats-defense', 'Lean4Terria.OriginalCavernEnemies', 'defense 3', 'life := 16, lifeMax := 16, damage := 13, defDamage := 13, defense := 2, defDefense := 2', 'life := 16, lifeMax := 16, damage := 13, defDamage := 13, defense := 3, defDefense := 2'),
    ('stats-width', 'Lean4Terria.OriginalCavernEnemies', 'width 24', '  let w : Nat := 22\n', '  let w : Nat := 24\n'),
    ('hit-dust-30', 'Lean4Terria.OriginalCavernEnemies', 'alive dust factor 25', '    while Float.ofNat i < dealt / Float.ofInt n.lifeMax * 30 do', '    while Float.ofNat i < dealt / Float.ofInt n.lifeMax * 25 do'),
    ('hit-dust-speed', 'Lean4Terria.OriginalCavernEnemies', 'alive dust speed -2', '      let (pool, particle, random) := out.pool.create (request ⟨single direction, -1⟩) out.random', '      let (pool, particle, random) := out.pool.create (request ⟨single direction, -2⟩) out.random'),
    ('death-dust-14', 'Lean4Terria.OriginalCavernEnemies', 'death dust 14', '  for _ in [:15] do\n', '  for _ in [:14] do\n'),
    ('death-gore-type', 'Lean4Terria.OriginalCavernEnemies', 'death gore 83', 'newGore grid out.goreOccupied 82 n.position', 'newGore grid out.goreOccupied 83 n.position'),
    ('gore-yx-order', 'Lean4Terria.OriginalCavernEnemies', 'gore draws x before y', '  let (up, random) := random.next 10 31\n  let (side, random) := random.next (-20) 21\n', '  let (side, random) := random.next (-20) 21\n  let (up, random) := random.next 10 31\n'),
    ('loot-depth-meter-90', 'Lean4Terria.OriginalCavernEnemies', 'depth meter 1/90', 'commonDrop env position 18 100', 'commonDrop env position 18 90'),
    ('loot-order', 'Lean4Terria.OriginalCavernEnemies', 'depth meter before chain knife', '  out := commonDrop env position 1325 250 #[36, 37, 38, 53, 54, 55, 39, 40, 56, 41, 57, 59, 60, 61] #[] out\n  out := commonDrop env position 18 100 #[62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80] #[] out\n', '  out := commonDrop env position 18 100 #[62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80] #[] out\n  out := commonDrop env position 1325 250 #[36, 37, 38, 53, 54, 55, 39, 40, 56, 41, 57, 59, 60, 61] #[] out\n'),
    ('loot-plain-roll', 'Lean4Terria.OriginalCavernEnemies', 'drop roll ignores luck', '  let (roll, loot) := OriginalCombat.Loot.rollLuck env.luck denominator loot\n', '  let (roll, loot) := OriginalCombat.Loot.rollLuck 0 denominator loot\n'),
    ('loot-no-amount-draw', 'Lean4Terria.OriginalCavernEnemies', 'no amount draw', '  let (amount, random) := loot.random.next low (high + 1)\n  let (prefixId, random) := naturalPrefix pool rejected random\n', '  let amount : Int := low\n  let (prefixId, random) := naturalPrefix pool rejected loot.random\n'),
    ('prefix-plain-1in3', 'Lean4Terria.OriginalCavernEnemies', 'plain prefix 1 in 3', '    let (plain, next) := random.next 0 4\n', '    let (plain, next) := random.next 0 3\n'),
    ('prefix-pool-short', 'Lean4Terria.OriginalCavernEnemies', 'depth meter pool without 80', 'commonDrop env position 18 100 #[62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80]', 'commonDrop env position 18 100 #[62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79]'),
    ('loot-5097-missing', 'Lean4Terria.OriginalCavernEnemies', 'no 5097 rule', '  out := commonDrop env position 5097 300\n    #[1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 36, 37, 38, 53, 54, 55, 39, 40, 56, 41, 57,\n      42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 59, 60, 61, 81] #[] out\n', ''),
    ('canhit-centers', 'Lean4Terria.OriginalCavernEnemies', 'line of sight from positions', '    (⟨single (v.x.toInt32.toInt + (dx / 2 : Nat)), single (v.y.toInt32.toInt + (dy / 2 : Nat))⟩ : Vector)', '    (⟨single v.x.toInt32.toInt, single v.y.toInt32.toInt⟩ : Vector)'),
]

MUTANTS_GRANITE = [
    ('g-stats-life', 'Lean4Terria.OriginalCavernEnemies', 'life 45', 'life := 40, lifeMax := 40, damage := 24', 'life := 45, lifeMax := 45, damage := 24'),
    ('g-stats-height', 'Lean4Terria.OriginalCavernEnemies', 'height 32', '  let h : Nat := 30\n', '  let h : Nat := 32\n'),
    ('g-kb-resist', 'Lean4Terria.OriginalCavernEnemies', 'knock-back resist 0.5', 'Float32.ofBits 1058642330', 'Float32.ofBits 1056964608'),
    ('g-nograv-kept', 'Lean4Terria.OriginalCavernEnemies', 'AI does not reset noGravity', '  let mut g := { g with noGravity := true, noTileCollide := false, dontTakeDamage := false }', '  let mut g := { g with noTileCollide := false, dontTakeDamage := false }'),
    ('g-expert-roll-5', 'Lean4Terria.OriginalCavernEnemies', 'expert curl 1 in 5', '    let (roll, next) := rng.next 6\n', '    let (roll, next) := rng.next 5\n'),
    ('g-expert-no-draw', 'Lean4Terria.OriginalCavernEnemies', 'expert hit draws nothing', '  if n.justHit && expert then\n', '  if n.justHit && expert && false then\n'),
    ('g-shell-friction', 'Lean4Terria.OriginalCavernEnemies', 'shell friction 0.97', 'velocity.x := n.velocity.x * 0.98, ai1 := n.ai1 + 1', 'velocity.x := n.velocity.x * 0.97, ai1 := n.ai1 + 1'),
    ('g-shell-120', 'Lean4Terria.OriginalCavernEnemies', 'shell 100 updates', '    if !(n.ai1 < 120) then', '    if !(n.ai1 < 100) then'),
    ('g-shell-gravity', 'Lean4Terria.OriginalCavernEnemies', 'shell keeps noGravity', '    g := { g with dontTakeDamage := true, noGravity := false }', '    g := { g with dontTakeDamage := true }'),
    ('g-look-no-target', 'Lean4Terria.OriginalCavernEnemies', 'state 0 skips TargetClosest', '    n := OriginalGreenSlime.targetClosest players n\n    let p := OriginalGreenSlime.playerAt players n.target\n    if canHit grid n.center 1 1 p.center 1 1 then\n      return', '    let p := OriginalGreenSlime.playerAt players n.target\n    if canHit grid n.center 1 1 p.center 1 1 then\n      return'),
    ('g-push-no-quarter', 'Lean4Terria.OriginalCavernEnemies', 'push aims at the centre', '    let push : Vector := ⟨push.x, push.y - single (p.height / 4 : Nat)⟩\n', ''),
    ('g-detour-8', 'Lean4Terria.OriginalCavernEnemies', 'detour threshold 16', '    if vlength gap > 8 && canHit grid c 1 1 across 1 1 then', '    if vlength gap > 16 && canHit grid c 1 1 across 1 1 then'),
    ('g-detour-recompute', 'Lean4Terria.OriginalCavernEnemies', 'second detour recomputes the gap', '      if vlength gap > 8 && canHit grid c 1 1 down 1 1 && canHit grid down 1 1 p.position 1 1 then', '      if vlength (vsub down c) > 8 && canHit grid c 1 1 down 1 1 && canHit grid down 1 1 p.position 1 1 then'),
    ('g-detour-target-center', 'Lean4Terria.OriginalCavernEnemies', 'second detour checks the target centre', 'canHit grid down 1 1 p.position 1 1 then', 'canHit grid down 1 1 p.center 1 1 then'),
    ('g-push-0.4', 'Lean4Terria.OriginalCavernEnemies', 'push 0.4', 'velocity := n.velocity + vscale (vnormalize push) 0.5, ai0 := 4', 'velocity := n.velocity + vscale (vnormalize push) 0.4, ai0 := 4'),
    ('g-chase-speed', 'Lean4Terria.OriginalCavernEnemies', 'chase speed distance / 250', '    let speed : Float32 := 2 + vlength v / 200\n', '    let speed : Float32 := 2 + vlength v / 250\n'),
    ('g-chase-inertia', 'Lean4Terria.OriginalCavernEnemies', 'chase inertia 40', '    n := { n with velocity := vdiv (vscale n.velocity 49 + v) 50 }', '    n := { n with velocity := vdiv (vscale n.velocity 39 + v) 40 }'),
    ('g-chase-reciprocal', 'Lean4Terria.OriginalCavernEnemies', 'division as reciprocal multiply', '    n := { n with velocity := vdiv (vscale n.velocity 49 + v) 50 }', '    n := { n with velocity := vscale (vscale n.velocity 49 + v) (1 / 50) }'),
    ('g-chase-keeps', 'Lean4Terria.OriginalCavernEnemies', 'chase never loses sight', '    if !canHit grid n.center 1 1 p.center 1 1 then n := { n with ai0 := 0, ai1 := 0 }\n', ''),
    ('g-detour-inertia', 'Lean4Terria.OriginalCavernEnemies', 'detour inertia 4', '    n := { n with velocity := vdiv (vscale n.velocity 2 + vscale (vnormalize v) 1) 3 }', '    n := { n with velocity := vdiv (vscale n.velocity 3 + vscale (vnormalize v) 1) 4 }'),
    ('g-detour-collide', 'Lean4Terria.OriginalCavernEnemies', 'detour ignores collisions', '    if n.collideX || n.collideY then n := { n with ai0 := 4, ai1 := 0 }\n', ''),
    ('g-detour-800', 'Lean4Terria.OriginalCavernEnemies', 'detour gives up at 600', '    if distance < 1 || distance > 800 ||', '    if distance < 1 || distance > 600 ||'),
    ('g-bounce-0.8', 'Lean4Terria.OriginalCavernEnemies', 'bounce keeps 0.7', '    if n.collideX then n := { n with velocity.x := n.velocity.x * -0.8 }', '    if n.collideX then n := { n with velocity.x := n.velocity.x * -0.7 }'),
    ('g-bounce-y', 'Lean4Terria.OriginalCavernEnemies', 'no floor bounce', '    if n.collideY then n := { n with velocity.y := n.velocity.y * -0.8 }\n', ''),
    ('g-bounce-speed', 'Lean4Terria.OriginalCavernEnemies', 'bounce speed 2', 'vscale (vnormalize n.velocity) 1.5) 20 }', 'vscale (vnormalize n.velocity) 2) 20 }'),
    ('g-bounce-180', 'Lean4Terria.OriginalCavernEnemies', 'bounce gives up after 120', '    if n.ai1 > 180 then n := { n with ai0 := 0, ai1 := 0 }', '    if n.ai1 > 120 then n := { n with ai0 := 0, ai1 := 0 }'),
    ('g-probe-5', 'Lean4Terria.OriginalCavernEnemies', 'path probe every 4', '    if !(g.localAI0 < 5) &&', '    if !(g.localAI0 < 4) &&'),
    ('g-probe-margin', 'Lean4Terria.OriginalCavernEnemies', 'path probe margin 8', '(vsub n.position ⟨10, 10⟩) (n.width + 20) (n.height + 20)', '(vsub n.position ⟨8, 8⟩) (n.width + 16) (n.height + 16)'),
    ('g-probe-order', 'Lean4Terria.OriginalCavernEnemies', 'vertical detour first', '      let across : Vector := ⟨p.center.x, c.y⟩\n      if canHit grid c 1 1 across 1 1 && canHit grid c 1 1 across 1 1 && canHit grid p.center 1 1 across 1 1 then\n        return ({ g with body := detour n across }, rng)\n', '      let across : Vector := ⟨c.x, p.center.y⟩\n      if canHit grid c 1 1 across 1 1 && canHit grid c 1 1 across 1 1 && canHit grid p.center 1 1 across 1 1 then\n        return ({ g with body := detour n across }, rng)\n'),
    ('g-frame-period', 'Lean4Terria.OriginalCavernEnemies', 'frame every 4 updates', '  if n.frameCounter > 4 then n := { n with frameY := n.frameY + frameHeight, frameCounter := 0 }\n  if n.ai0 == -1 then', '  if n.frameCounter > 3 then n := { n with frameY := n.frameY + frameHeight, frameCounter := 0 }\n  if n.ai0 == -1 then'),
    ('g-frame-wrap', 'Lean4Terria.OriginalCavernEnemies', 'flight frames 0..12', '  if n.frameY > frameHeight * 11 then n := { n with frameY := 0 }', '  if n.frameY > frameHeight * 12 then n := { n with frameY := 0 }'),
    ('g-frame-shell-low', 'Lean4Terria.OriginalCavernEnemies', 'shell frames from 12', '    else if n.frameY < frameHeight * 13 then n := { n with frameY := frameHeight * 13 }', '    else if n.frameY < frameHeight * 12 then n := { n with frameY := frameHeight * 12 }'),
    ('g-rotation-shell', 'Lean4Terria.OriginalCavernEnemies', 'shell rotation set, not added', '    return { n with rotation := n.rotation + n.velocity.x * 0.2 }', '    return { n with rotation := n.velocity.x * 0.2 }'),
    ('g-fall-platforms', 'Lean4Terria.OriginalCavernEnemies', 'falls through platforms', '    n := updateCollision world.grid gravity false n\n  else', '    n := updateCollision world.grid gravity true n\n  else'),
    ('g-gravity-always', 'Lean4Terria.OriginalCavernEnemies', 'gravity step ignores noGravity', '  if !g.noGravity then\n    if !g.noTileCollide then', '  if true then\n    if !g.noTileCollide then'),
    ('g-normalize-div', 'Lean4Terria.OriginalCavernEnemies', 'normalize divides by the length', '  let inv : Float32 := 1 / (a.x * a.x + a.y * a.y).sqrt\n  ⟨a.x * inv, a.y * inv⟩', '  let len : Float32 := (a.x * a.x + a.y * a.y).sqrt\n  ⟨a.x / len, a.y / len⟩'),
    ('g-length-double', 'Lean4Terria.OriginalCavernEnemies', 'length in double', 'private def vlength (a : Vector) : Float32 := (a.x * a.x + a.y * a.y).sqrt', 'private def vlength (a : Vector) : Float32 := (a.x.toFloat * a.x.toFloat + a.y.toFloat * a.y.toFloat).sqrt.toFloat32'),
    ('g-dust-type', 'Lean4Terria.OriginalCavernEnemies', 'dust 241', 'typeId := 240, speed } :', 'typeId := 241, speed } :'),
    ('g-dust-frame-wrap', 'Lean4Terria.OriginalCavernEnemies', 'no frame wrap for type ≥ 100', 'dust := particle.elim out.dust (out.dust.push ∘ wrapDustFrame)', 'dust := particle.elim out.dust out.dust.push'),
    ('g-dust-alive-many', 'Lean4Terria.OriginalCavernEnemies', 'alive dust dmg / lifeMax * 30', '    while Float.ofNat i < dealt / Float.ofInt (n.lifeMax * 50) do', '    while Float.ofNat i < dealt / Float.ofInt n.lifeMax * 30 do'),
    ('g-dust-death-25', 'Lean4Terria.OriginalCavernEnemies', 'death dust 25', '  for _ in [:30] do\n    out := emit', '  for _ in [:25] do\n    out := emit'),
    ('g-dust-death-speed', 'Lean4Terria.OriginalCavernEnemies', 'death dust speed 2', '    out := emit out ⟨2.5 * single direction, -2.5⟩', '    out := emit out ⟨2 * single direction, -2⟩'),
    ('g-loot-statue', 'Lean4Terria.OriginalCavernEnemies', 'statue rule skipped', '  if !fromStatue then out := commonDrop env position 4036 50 #[] #[] out\n', ''),
    ('g-loot-block-range', 'Lean4Terria.OriginalCavernEnemies', 'granite block 5..9', '  out := commonDropRange env position 3086 1 5 10 #[] #[] out', '  out := commonDropRange env position 3086 1 5 9 #[] #[] out'),
    ('g-loot-block-no-roll', 'Lean4Terria.OriginalCavernEnemies', 'granite block without RollLuck(1)', '  out := commonDropRange env position 3086 1 5 10 #[] #[] out\n', '  out := { out with drops := out.drops }\n  out := (fun o => let (a, r) := o.random.next 5 11; let (d, r) := OriginalItems.rollDropAt position (OriginalItems.Stack.ofItem 3086 a.toNat) r env.grid; { o with drops := o.drops.push d, random := r }) out\n'),
    ('g-loot-order', 'Lean4Terria.OriginalCavernEnemies', 'helmet before 6167', '  out := commonDrop env position 6167 80 #[62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80] #[] out\n  out := commonDrop env position 3109 30 #[] #[] out\n', '  out := commonDrop env position 3109 30 #[] #[] out\n  out := commonDrop env position 6167 80 #[62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80] #[] out\n'),
    ('g-loot-4400', 'Lean4Terria.OriginalCavernEnemies', '4400 1/25', '  out := commonDrop env position 4400 20 #[] #[] out', '  out := commonDrop env position 4400 25 #[] #[] out'),
    ('g-loot-6167-no-prefix', 'Lean4Terria.OriginalCavernEnemies', '6167 without prefixes', '  out := commonDrop env position 6167 80 #[62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80] #[] out', '  out := commonDrop env position 6167 80 #[] #[] out'),
]

EQUIVALENT = {}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run_one(result_dir, corpus, driver, name, module, description, old, new):
    src_path = builder.REPO / (module.replace(".", "/") + ".lean")
    text = src_path.read_text()
    record = {"name": name, "module": module, "description": description, "driver": driver,
              "time": time.strftime("%Y-%m-%dT%H:%M:%S"), "sourceSha256": sha(text.encode()),
              "occurrences": text.count(old), "equivalence": EQUIVALENT.get(name)}
    if text.count(old) != 1:
        record.update(status="invalid-pattern")
        return record
    mutated = text.replace(old, new)
    tree = result_dir / name
    src = tree / (module.replace(".", "/") + ".lean")
    src.parent.mkdir(parents=True)
    src.write_text(mutated)
    record["mutatedSha256"] = sha(mutated.encode())
    out = tree / "build"
    try:
        exe = builder.build(out, driver, replacements={module: src}, roots=(module,), source_root=HERE / "frozen-src")
    except Exception as e:
        record.update(status="build-failed", error=str(e))
        return record
    receipt = json.loads((out / "receipt.json").read_text())
    record["executableSha256"] = receipt["executable"]["sha256"]
    record["responseFileSha256"] = receipt["responseFile"]["sha256"]
    totals, first, codes, errors = [], [], [], []
    for k, c in enumerate(str(corpus).split(",")):
        p = subprocess.run([str(exe), *c.split("|")], cwd=HERE, capture_output=True, text=True, timeout=3600)
        (tree / f"replay-{k}.log").write_text(p.stdout + p.stderr)
        t = [l for l in p.stdout.splitlines() if l.startswith("TOTAL")]
        totals.append(t[0] if t else None)
        first += [l for l in p.stderr.splitlines() if l.startswith("MISMATCH")][:1]
        codes.append(p.returncode)
        if not t: errors.append(p.stderr[-400:])
    status = "detected" if any(codes) else ("equivalent" if name in EQUIVALENT else "SURVIVED")
    record.update(status=status, exitCodes=codes, total=totals, firstMismatches=[m[:300] for m in first], runtimeError=errors or None)
    return record


def main():
    run_name, corpus = sys.argv[1], ",".join("|".join(str(Path(x).resolve()) for x in c.split("|")) for c in sys.argv[2].split(","))
    jobs = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    only = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != "-" else None
    driver, mutants = ("ReplayGranite.lean", MUTANTS_GRANITE) if len(sys.argv) > 5 and sys.argv[5] == "granite" else ("ReplayCavern.lean", MUTANTS)
    names = [m[0] for m in mutants]
    assert len(names) == len(set(names))
    result_dir = HERE / "controls" / run_name
    result_dir.mkdir(parents=True, exist_ok=False)
    todo = [m for m in mutants if not only or only in m[0]]
    results = []
    with ThreadPoolExecutor(jobs) as pool:
        for record in pool.map(lambda m: run_one(result_dir, corpus, driver, *m), todo):
            record["run"] = run_name
            results.append(record)
            with (HERE / "negative-attempts.ndjson").open("a") as f:
                f.write(json.dumps(record) + "\n")
            print(record["status"], record["name"], record.get("total") or record.get("error", "")[:150], flush=True)
    summary = {s: sum(r["status"] == s for r in results) for s in sorted({r["status"] for r in results})}
    (result_dir / "results.json").write_text(json.dumps({"corpus": str(corpus), "corpusSha256": [sha(Path(c.split("|")[0]).read_bytes()) for c in corpus.split(",")],
                                                         "summary": summary, "results": results}, indent=2) + "\n")
    print(summary)


if __name__ == "__main__":
    main()
