import Lean.Data.Json
import Lean4Terria.OriginalNightEnemies
import Lean4Terria.OriginalTileRules


open Lean Lean4Terria
open OriginalGreenSlime (Rng Slime)
open OriginalNightEnemies (Enemy Effect Step)
open OriginalCollision (Vector Grid TileRules)
open OriginalWorld (Tile LiquidKind)

private def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
private def int (j : Json) : Int := j.getInt?.toOption.getD 0
private def nat (j : Json) : Nat := (int j).toNat
private def flag (j : Json) : Bool := j.getBool?.toOption.getD (int j != 0)
private def str (j : Json) : String := j.getStr?.toOption.getD ""
private def f64 (j : Json) : Float := (j.getNum?.toOption.getD 0).toFloat
private def f32 (j : Json) : Float32 := Float32.ofBits (nat j).toUInt32

private def vec (j : Json) : Vector :=
  let a := arr j
  ⟨f32 a[0]!, f32 a[1]!⟩

private def rect (j : Json) : Int × Int × Int × Int :=
  let a := arr j
  (int a[0]!, int a[1]!, int a[2]!, int a[3]!)

private def readRng (j : Json) : Rng :=
  ⟨(arr (j.getObjValD "table")).map (Int32.ofInt ∘ int), nat (j.getObjValD "index")⟩

private def readPlayer (j : Json) : OriginalGreenSlime.Player :=
  let f := j.getObjValD
  { index := 1, active := flag (f "active"), dead := flag (f "dead"), ghost := flag (f "ghost")
    position := vec (f "position"), width := nat (f "width"), height := nat (f "height")
    aggro := int (f "aggro"), itemAnimation := int (f "itemAnimation") }

private def readEnemy (j : Json) : Enemy :=
  let f := j.getObjValD
  let ai := arr (f "ai")
  { npcType := int (f "type"), netId := int (f "netID")
    lastInteraction := int (f "lastInteraction"), noGravity := flag (f "noGravity"), noTileCollide := flag (f "noTileCollide")
    wetCount := nat (f "wetCount"), lavaWet := flag (f "lavaWet"), honeyWet := flag (f "honeyWet"), shimmerWet := flag (f "shimmerWet")
    body :=
      { active := flag (f "active"), position := vec (f "position"), velocity := vec (f "velocity")
        oldPosition := vec (f "oldPosition"), oldVelocity := vec (f "oldVelocity")
        width := nat (f "width"), height := nat (f "height")
        direction := int (f "direction"), directionY := int (f "directionY")
        oldDirection := int (f "oldDirection"), oldDirectionY := int (f "oldDirectionY")
        spriteDirection := int (f "spriteDirection"), target := int (f "target")
        oldTarget := int (f "oldTarget"), targetRect := rect (f "targetRect")
        ai0 := f32 ai[0]!, ai1 := f32 ai[1]!, ai2 := f32 ai[2]!, ai3 := f32 ai[3]!
        collideX := flag (f "collideX"), collideY := flag (f "collideY"), wet := flag (f "wet")
        life := int (f "life"), lifeMax := int (f "lifeMax"), damage := int (f "damage")
        defDamage := int (f "defDamage"), defense := int (f "defense"), defDefense := int (f "defDefense")
        color := let a := arr (f "color"); ⟨nat a[0]!,nat a[1]!,nat a[2]!,nat a[3]!⟩
        value := f32 (f "value"), knockBackResist := f32 (f "knockBackResist"), alpha := nat (f "alpha"), npcSlots := f32 (f "npcSlots")
        playerInteraction := (arr (f "playerInteraction")).any flag
        immune := (arr (f "immune")).map int
        timeLeft := int (f "timeLeft")
        scale := f32 (f "scale"), rotation := f32 (f "rotation"), gfxOffY := f32 (f "gfxOffY")
        stepSpeed := f32 (f "stepSpeed"), stairFall := flag (f "stairFall")
        soundDelay := int (f "soundDelay"), aiAction := int (f "aiAction")
        justHit := flag (f "justHit"), netUpdate := flag (f "netUpdate")
        despawnEncouraged := flag (f "despawnEncouraged")
        frameY := (rect (f "frame")).2.1, frameCounter := Float.ofBits (nat (f "frameCounter")).toUInt64 } }

private def expect [BEq α] [Repr α] (field : String) (actual expected : α) : Except String Unit := do
  unless actual == expected do
    throw s!"{field}: Lean {repr actual}; original {repr expected}"

private def floats (f : Float32) : Float × UInt32 := (f.toFloat, f.toBits)

private def compare (actual expected : Enemy) : Except String Unit := do
  let a := actual.body
  let b := expected.body
  expect "netID/type" (actual.netId, actual.npcType) (expected.netId, expected.npcType)
  expect "body metadata" (a.width,a.height,a.damage,a.alpha,a.color,actual.lastInteraction,a.playerInteraction,actual.noTileCollide)
    (b.width,b.height,b.damage,b.alpha,b.color,expected.lastInteraction,b.playerInteraction,expected.noTileCollide)
  expect "position" (floats a.position.x, floats a.position.y) (floats b.position.x, floats b.position.y)
  expect "velocity" (floats a.velocity.x, floats a.velocity.y) (floats b.velocity.x, floats b.velocity.y)
  expect "oldPosition" (floats a.oldPosition.x, floats a.oldPosition.y) (floats b.oldPosition.x, floats b.oldPosition.y)
  expect "oldVelocity" (floats a.oldVelocity.x, floats a.oldVelocity.y) (floats b.oldVelocity.x, floats b.oldVelocity.y)
  expect "directions" (a.direction, a.directionY, a.spriteDirection, a.oldDirection, a.oldDirectionY)
    (b.direction, b.directionY, b.spriteDirection, b.oldDirection, b.oldDirectionY)
  expect "collisions / gravity" (a.collideX, a.collideY, a.stairFall, actual.noGravity)
    (b.collideX, b.collideY, b.stairFall, expected.noGravity)
  expect "liquid" (a.wet, actual.wetCount, actual.lavaWet, actual.honeyWet, actual.shimmerWet)
    (b.wet, expected.wetCount, expected.lavaWet, expected.honeyWet, expected.shimmerWet)
  expect "combat stats" (a.lifeMax,a.defDamage,a.defense,a.defDefense,a.immune) (b.lifeMax,b.defDamage,b.defense,b.defDefense,b.immune)
  expect "defaults bits" (a.scale.toBits,a.value.toBits,a.knockBackResist.toBits,a.npcSlots.toBits) (b.scale.toBits,b.value.toBits,b.knockBackResist.toBits,b.npcSlots.toBits)
  expect "tracking" (a.target, a.oldTarget, a.targetRect) (b.target, b.oldTarget, b.targetRect)
  expect "active / timeLeft" (a.active, a.timeLeft, a.despawnEncouraged) (b.active, b.timeLeft, b.despawnEncouraged)
  expect "gfxOffY / stepSpeed" (floats a.gfxOffY, floats a.stepSpeed) (floats b.gfxOffY, floats b.stepSpeed)
  expect "rotation" (floats a.rotation) (floats b.rotation)
  expect "animation" (a.frameY, a.frameCounter.toBits)
    (b.frameY, b.frameCounter.toBits)
  expect "AI timers" (a.ai0.toBits, a.ai1.toBits, a.ai2.toBits, a.ai3.toBits)
    (b.ai0.toBits, b.ai1.toBits, b.ai2.toBits, b.ai3.toBits)
  expect "life / effects" (a.life, a.lifeMax, a.soundDelay, a.netUpdate, a.justHit, a.aiAction)
    (b.life, b.lifeMax, b.soundDelay, b.netUpdate, b.justHit, b.aiAction)


private def world (name : String) (day : Bool) : OriginalGreenSlime.World :=
  { grid := { width := 512, height := 600
              tileAt := fun x y =>
                let solid := (y ≥ 150 && !(name == "cliff" && x ≥ 247 && x < 260 && y < 180)) ||
                  (name == "wall" && x == 248 && y ≥ 142 && y < 150) ||
                  (name == "step" && x ≥ 248 && x < 250 && y == 149)
                { id := if name.startsWith "door" && x == 248 && y ≥ 146 && y < 150 then (if y ≥ 147 then some 10 else some 0) else if solid then some 0 else none
                  frame := if name.startsWith "door" && x == 248 && y ≥ 147 && y < 150 then some (0,(y-147)*18) else none
                  liquid := if name.startsWith "water" && x ≥ 244 && x < 251 && y ≥ 145 && y < 150 then some ⟨.water,255⟩ else none }
              rules := fun id => { solid := id == 0 || id == 10, closedDoor := id == 10 } }
    dayTime := day, worldSurface := 150, rockLayer := 300, screenWidth := 1920, screenHeight := 1200 }

private def run (path : String) : IO Unit := do
  let j ← IO.ofExcept <| (Json.parse (← IO.FS.readFile path)).mapError IO.userError
  let mut ticks := 0
  let mut updates := 0
  for c in arr (j.getObjValD "cases") do
    let f := c.getObjValD
    let name := str (f "name")
    let id := int (f "netId")
    let some birth := OriginalNightEnemies.spawn (world name false).grid id 3920 2400 | throw <| IO.userError "spawn missing"
    let mut enemy := if name == "air" then { birth with body.position := ⟨3920,2200⟩ } else birth
    if name == "scaled-small" then enemy := {enemy with body.scale:=0.75}
    if name == "scaled-large" then enemy := {enemy with body.scale:=1.3}
    if name == "immune" then enemy := {enemy with body.immune:=enemy.body.immune.set! 0 2 |>.set! 254 1 |>.set! 255 5}
    let mut secondary : Option Enemy := if name == "multi" then OriginalNightEnemies.spawn (world name false).grid 2 3980 2300 else none
    if let some other := secondary then IO.ofExcept <| (compare other (readEnemy (f "secondaryBirth"))).mapError IO.userError
    let mut rng := Rng.seed (int (f "seed"))
    IO.ofExcept <| (compare enemy (readEnemy (f "birth"))).mapError IO.userError
    IO.ofExcept <| (expect "birth rng" rng (readRng (f "before"))).mapError IO.userError
    let audioEnabled := flag (f "audioOn")
    let mut audio : OriginalNightEnemies.AudioState := {}
    let audioContext : OriginalNightEnemies.AudioContext := {supported:=audioEnabled,cameraCenter:=⟨3960,2252⟩}
    let mut pool : OriginalForestGuideArrow.DustPool := { viewport := some { position := ⟨3400,1900⟩, width := 1120, height := 704 } }
    let mut dust : Array OriginalForestGuideArrow.DustParticle := #[]
    for row in arr (f "rows") do
      let tick := nat (row.getObjValD "tick")
      let p : OriginalGreenSlime.Player := { index := 0, position := if name == "water-toggle" then (if tick / 150 % 2 == 0 then ⟨3900,2358⟩ else ⟨4020,2358⟩) else if name == "far" && tick ≥ 40 then ⟨500,500⟩ else ⟨4020,2358⟩, dead := name == "dead" && tick ≥ 40 }
      let players := if name == "target-switch" then #[p,{index:=1,position:=⟨3900,2358⟩,dead:=40≤tick&&tick<120,ghost:=120≤tick&&tick<200}] else #[p]
      if name == "hit" && tick == 40 then enemy := { enemy with body := { enemy.body with justHit := true, velocity := ⟨-3,-2⟩, life := 30 } }
      if name == "life-zero" && tick == 40 then enemy := {enemy with body.life:=0}
      if name == "water-toggle" && tick == 300 then audio := {audio with splashBusy:=false}
      let (next,nextAudio,played) ← if audioEnabled then
        match OriginalNightEnemies.updateWithAudio (world name (name == "day" && tick ≥ 40)) players rng enemy pool audioContext audio with
        | .ok out => pure out
        | .error e => throw <| IO.userError s!"audio {id}/{name}/{tick}: {e}"
        else
          match OriginalNightEnemies.update (world name (name == "day" && tick ≥ 40)) players rng enemy pool with
          | .ok out => pure (out,audio,#[])
          | .error e => throw <| IO.userError s!"{id}/{name}/{tick} boundary {e}"
      audio := nextAudio
      let (next, secondaryNext, played) ← match secondary with
        | none => pure (next, none, played)
        | some other => do
          let (step,nextAudio,extraPlayed) ← if audioEnabled then
            match OriginalNightEnemies.updateWithAudio (world name false) #[p] next.rng other next.dustPool audioContext audio with
            | .error e => throw <| IO.userError s!"secondary audio {tick}: {e}"
            | .ok out => pure out
            else
              match OriginalNightEnemies.update (world name false) #[p] next.rng other next.dustPool with
              | .error e => throw <| IO.userError s!"secondary {tick}: {e}"
              | .ok out => pure (out,audio,#[])
          audio := nextAudio
          pure ({next with rng := step.rng, dustPool := step.dustPool, dust := next.dust ++ step.dust}, some step.enemy, played ++ extraPlayed)
      dust := dust ++ next.dust
      let check := do
        let nativePlayed := (arr (row.getObjValD "voiceOps")).filter fun (x : Json) => str (x.getObjValD "kind") == "play"
        expect "played sounds" played.size nativePlayed.size
        for k in [:played.size] do
          let some sound := played[k]? | throw "played index"
          let fields := nativePlayed[k]!.getObjValD
          expect "asset" sound.asset (str (fields "asset"))
          expect "audio parameters" (sound.volume.toBits,sound.pan.toBits,sound.pitch.toBits) ((nat (fields "volume")).toUInt32,(nat (fields "pan")).toUInt32,(nat (fields "pitch")).toUInt32)
        if let some other := secondaryNext then compare other (readEnemy (row.getObjValD "secondary"))
        compare next.enemy (readEnemy (row.getObjValD "body"))
        let nativeDust := arr (row.getObjValD "dust")
        expect "live dust count" dust.size nativeDust.size
        for a in dust do
          let i := a.slot
          let b := nativeDust[i]!.getObjValD
          expect s!"dust{i} position" (a.position.x.toBits,a.position.y.toBits) ((vec (b "position")).x.toBits,(vec (b "position")).y.toBits)
          expect s!"dust{i} velocity" (a.velocity.x.toBits,a.velocity.y.toBits) ((vec (b "velocity")).x.toBits,(vec (b "velocity")).y.toBits)
          expect s!"dust{i} attributes" (a.request.typeId,a.request.alpha,a.scale.toBits,a.noGravity) (nat (b "type"),int (b "alpha"),(f32 (b "scale")).toBits,flag (b "noGravity"))
          expect s!"dust{i} frame" (a.frame.x,a.frame.y,a.frame.w,a.frame.h) (rect (b "frame"))
        expect "full RNG" next.rng (readRng (row.getObjValD "rng"))
      match check with
      | .ok () => pure ()
      | .error e => throw <| IO.userError s!"{id}/{name}/{tick}: {e}"
      secondary := secondaryNext
      enemy := next.enemy
      rng := next.rng
      pool := next.dustPool
      ticks := ticks + 1
      updates := updates + if secondary.isSome then 2 else 1
    IO.println s!"PASS {id}/{name}: {(arr (f "rows")).size} continuous updates"
  IO.println s!"PASS total {ticks} ticks / {updates} NPC calls, independent states, full56 RNG and f32/f64 bits"

def main (args : List String) : IO Unit := do
  let some path := args.head? | throw <| IO.userError "native JSON required"
  run path
