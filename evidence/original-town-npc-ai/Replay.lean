import Lean.Data.Json
import Std.Data.HashMap
import Std.Data.HashSet
import Lean4Terria.OriginalTownNpcAI
open Lean Lean4Terria Lean4Terria.OriginalTownNpcAI
open OriginalCollision (Vector Grid TileRules)

/-! leafkit replay of `OriginalTownNpcAI` against the TownProbe corpus.
usage: replay corpus.ndjson... ; one `PASS …` line per corpus, or `FIRST MISMATCH …` on stderr and exit 1. -/

def jnum (j : Json) : Int := j.getInt?.toOption.getD 0
def num (j : Json) (k : String) : Int := jnum (j.getObjValD k)
def arr (j : Json) : Array Json := j.getArr?.toOption.getD #[]
def jb (j : Json) : Bool := j.getBool?.toOption.getD false
def f32 (j : Json) : Float32 := Float32.ofBits (jnum j).toNat.toUInt32
def f64 (j : Json) : Float := Float.ofBits (jnum j).toNat.toUInt64
def str (j : Json) : String := j.getStr?.toOption.getD ""

def rngHash (rng : UnifiedRandom) : String := Id.run do
  let (table, index) := rng.state
  let mut h : UInt64 := 14695981039346656037
  let mix (h : UInt64) (v : UInt32) : UInt64 := Id.run do
    let mut h := h
    for k in [:4] do
      h := (h ^^^ ((v >>> (8 * k.toUInt32)) &&& 255).toUInt64) * 1099511628211
    return h
  for v in table do h := mix h v.toUInt32
  h := mix h index.toUInt32
  return toString h

/-- The static tables of the survey record. -/
structure Survey where
  json : Json
  types : Std.HashMap Int Json

def set (s : Survey) (k : String) : Std.HashSet Int := (arr (s.json.getObjValD k)).foldl (init := {}) fun a v => a.insert (jnum v)
def ints (s : Survey) (k : String) : Array Int := (arr (s.json.getObjValD k)).map jnum

def tables (s : Survey) : Tables :=
  let tc := set s "tileCut"; let av := set s "avoidedByNPCs"; let sat := set s "canBeSatOnForNPCs"
  let inter := set s "interactableByNPCs"; let drip := set s "isADripTile"; let dun := set s "tileDungeon"
  let ddr := ints s "dangerDetectRange"; let ps := ints s "prettySafe"; let atyp := ints s "attackType"
  let aac := ints s "attackAverageChance"; let atime := ints s "attackTime"; let nfc := ints s "npcFrameCount"
  let afc := ints s "attackFrameCount"; let efc := ints s "extraFramesCount"; let pet := set s "isTownPet"
  let crit := set s "critterThatCanTurnOnPlayers"; let isu := set s "ignoredByNpcStepUp"
  let at? (a : Array Int) (t : Int) (d : Int) : Int := if 0 ≤ t && t < a.size then a[t.toNat]! else d
  { tileCut := fun t => tc.contains t.toNat, avoidedByNPCs := fun t => av.contains t.toNat,
    canBeSatOnForNPCs := fun t => sat.contains t.toNat, interactableByNPCs := fun t => inter.contains t.toNat,
    isADripTile := fun t => drip.contains t.toNat, tileDungeon := fun t => dun.contains t.toNat,
    dangerDetectRange := fun t => at? ddr t (-1), prettySafe := fun t => at? ps t (-1), attackType := fun t => at? atyp t (-1),
    attackAverageChance := fun t => at? aac t 0, attackTime := fun t => at? atime t 0, npcFrameCount := fun t => at? nfc t 1,
    attackFrameCount := fun t => at? afc t 0, extraFramesCount := fun t => at? efc t 0, isTownPet := fun t => pet.contains t,
    critterThatCanTurnOnPlayers := fun t => crit.contains t, ignoredByNpcStepUp := fun t => isu.contains t.toNat }

def world (s : Survey) (c : Json) : World := Id.run do
  let w := c.getObjValD "world"
  let wd := (num w "W").toNat
  let ht := (num w "H").toNat
  let ground := (arr (c.getObjValD "ground")).map jnum
  let mut over : Std.HashMap (Int × Int) OriginalWorld.Tile := {}
  for t in arr (c.getObjValD "tiles") do
    let e := arr t
    let ty := jnum e[2]!
    over := over.insert (jnum e[0]!, jnum e[1]!)
      { id := if ty < 0 then none else some ty.toNat.toUInt16, frame := some (jnum e[3]!, jnum e[4]!), wall := (jnum e[5]!).toNat.toUInt16,
        shape := let sh := if e.size > 6 then jnum e[6]! else 0
                 if 1 ≤ sh && sh ≤ 4 then .slope sh.toNat.toUInt8 else if sh == 5 then .halfBlock else .full }
  let solid := set s "tileSolid"; let top := set s "tileSolidTop"; let plat := set s "platforms"
  let tileAt : Nat → Nat → OriginalWorld.Tile := fun x y =>
    match over.get? (x, y) with
    | some t => t
    | none =>
      let g := if x < ground.size then ground[x]! else -1
      if g ≥ 0 && (y : Int) ≥ g then { id := some 0, frame := some (0, 0) } else { frame := some (0, 0) }
  let rules : UInt16 → TileRules := fun id =>
    { solid := solid.contains id.toNat, solidTop := top.contains id.toNat, platform := plat.contains id.toNat, closedDoor := id == 10 }
  return { grid := { width := wd, height := ht, tileAt, rules }, tables := tables s, worldSurface := f64 (w.getObjValD "worldSurface"), maxTilesX := wd, maxTilesY := ht, dayTime := jb (w.getObjValD "dayTime"), raining := jb (w.getObjValD "raining"), eclipse := jb (w.getObjValD "eclipse"), slimeRain := jb (w.getObjValD "slimeRain"), invasionType := num w "invasionType", downedBoss1 := jb (w.getObjValD "downedBoss1"), downedBoss2 := jb (w.getObjValD "downedBoss2"), downedBoss3 := jb (w.getObjValD "downedBoss3"), downedSlimeKing := jb (w.getObjValD "downedSlimeKing"), downedQueenBee := jb (w.getObjValD "downedQueenBee"), hardMode := jb (w.getObjValD "hardMode"), combatBookWasUsed := jb (w.getObjValD "combatBookWasUsed"), sWidth := num s.json "sWidth", sHeight := num s.json "sHeight", safeRangeX := num s.json "safeRangeX", safeRangeY := num s.json "safeRangeY", bottomWorld := Float32.ofNat (ht * 16), frameHeight := fun _ => 1 }

/-- An NPC from the frame-0 snapshot (`NpcState` of the probe) and the type's `SetDefaults` survey entry. -/
def npcOf (s : Survey) (type : Int) (e : Array Json) : Npc :=
  let d := s.types.getD type Json.null
  let v (k : Nat) := e[k]!
  { whoAmI := (jnum (v 0)).toNat, type, active := jb (v 1), aiStyle := num d "aiStyle", townNPC := jb (d.getObjValD "townNPC"),
    friendly := jb (d.getObjValD "friendly"), damage := num d "damage",
    chaseable := !jb (d.getObjValD "friendly") && num d "damage" > 0 && num d "lifeMax" > 5,
    position := ⟨f32 (v 2), f32 (v 3)⟩, velocity := ⟨f32 (v 4), f32 (v 5)⟩, oldPosition := ⟨f32 (v 6), f32 (v 7)⟩,
    oldVelocity := ⟨f32 (v 8), f32 (v 9)⟩, width := num d "width", height := num d "height",
    direction := jnum (v 10), directionY := jnum (v 11), spriteDirection := jnum (v 12), oldDirection := jnum (v 13),
    ai0 := f32 (v 14), ai1 := f32 (v 15), ai2 := f32 (v 16), ai3 := f32 (v 17),
    localAI0 := f32 (v 18), localAI1 := f32 (v 19), localAI2 := f32 (v 20), localAI3 := f32 (v 21),
    frameY := jnum (v 22), frameCounter := f64 (v 23), homeTileX := jnum (v 24), homeTileY := jnum (v 25), homeless := jb (v 26),
    closeDoor := jb (v 27), doorX := jnum (v 28), doorY := jnum (v 29), defense := jnum (v 30), life := jnum (v 31),
    lifeMax := jnum (v 32), defLifeMax := num d "lifeMax", defDefense := num d "defDefense",
    gfxOffY := f32 (v 33), stepSpeed := f32 (v 34), stairFall := jb (v 35), collideX := jb (v 36), collideY := jb (v 37),
    breath := jnum (v 38), friendlyRegen := jnum (v 39), immune255 := jnum (v 40), netUpdate := jb (v 41), wet := jb (v 42),
    lookForHomeTimeout := jnum (v 43), dontTakeDamage := jb (v 44) }

def stateOf (n : Npc) : Array Json :=
  let b (x : Float32) : Json := toJson x.toBits.toNat
  #[toJson n.whoAmI, toJson n.active, b n.position.x, b n.position.y, b n.velocity.x, b n.velocity.y, b n.oldPosition.x,
    b n.oldPosition.y, b n.oldVelocity.x, b n.oldVelocity.y, toJson n.direction, toJson n.directionY, toJson n.spriteDirection,
    toJson n.oldDirection, b n.ai0, b n.ai1, b n.ai2, b n.ai3, b n.localAI0, b n.localAI1, b n.localAI2, b n.localAI3,
    toJson n.frameY, toJson n.frameCounter.toBits.toNat, toJson n.homeTileX, toJson n.homeTileY, toJson n.homeless, toJson n.closeDoor,
    toJson n.doorX, toJson n.doorY, toJson n.defense, toJson n.life, toJson n.lifeMax, b n.gfxOffY, b n.stepSpeed, toJson n.stairFall,
    toJson n.collideX, toJson n.collideY, toJson n.breath, toJson n.friendlyRegen, toJson n.immune255, toJson n.netUpdate,
    toJson n.wet, toJson n.lookForHomeTimeout, toJson n.dontTakeDamage]

def fieldNames : Array String := #["whoAmI", "active", "position.X", "position.Y", "velocity.X", "velocity.Y", "oldPosition.X",
  "oldPosition.Y", "oldVelocity.X", "oldVelocity.Y", "direction", "directionY", "spriteDirection", "oldDirection", "ai[0]", "ai[1]",
  "ai[2]", "ai[3]", "localAI[0]", "localAI[1]", "localAI[2]", "localAI[3]", "frame.Y", "frameCounter", "homeTileX", "homeTileY",
  "homeless", "closeDoor", "doorX", "doorY", "defense", "life", "lifeMax", "gfxOffY", "stepSpeed", "stairFall", "collideX", "collideY",
  "breath", "friendlyRegen", "immune[255]", "netUpdate", "wet", "lookForHomeTimeout", "dontTakeDamage"]

structure Tally where
  counts : Std.HashMap String Nat := {}
def Tally.add (t : Tally) (k : String) (n : Nat := 1) : Tally := { counts := t.counts.insert k (t.counts.getD k 0 + n) }

def framesCase (s : Survey) (c out : Json) (t : Tally) : Except String Tally := do
  let w := world s c
  let frames := arr (out.getObjValD "frames")
  let f0 := frames[0]!
  let slots := (arr (c.getObjValD "update")).map (fun j => (jnum j).toNat)
  let declared := arr (c.getObjValD "npcs")
  -- Main.npc[0..199]: the declared slots, the town ones from the frame-0 snapshot
  let mut npcs : Array Npc := (List.range 200).toArray.map fun k => { whoAmI := k }
  let snaps := arr (f0.getObjValD "npcs")
  for e in declared do
    let slot := (num e "slot").toNat
    let type := num e "type"
    match snaps.find? (fun v => (jnum (arr v)[0]!).toNat == slot) with
    | some v => npcs := npcs.set! slot (npcOf s type (arr v))
    | none =>
      let d := s.types.getD type Json.null
      npcs := npcs.set! slot { whoAmI := slot, type, active := true, aiStyle := num d "aiStyle", townNPC := jb (d.getObjValD "townNPC"), friendly := jb (d.getObjValD "friendly"), damage := num d "damage", chaseable := !jb (d.getObjValD "friendly") && num d "damage" > 0 && num d "lifeMax" > 5, position := ⟨f32 (e.getObjValD "x"), f32 (e.getObjValD "y")⟩, width := num d "width", height := num d "height", direction := num e "direction", life := num d "lifeMax", lifeMax := num d "lifeMax" }
  let players := (arr (c.getObjValD "players")).map fun p =>
    ({ index := (num p "slot").toNat, position := ⟨f32 (p.getObjValD "x"), f32 (p.getObjValD "y")⟩,
       talkNPC := if (p.getObjValD "talkNPC").isNull then -1 else num p "talkNPC" } : Player)
  let watch := (arr (c.getObjValD "watch")).map fun e => (jnum (arr e)[0]!, jnum (arr e)[1]!)
  let mut sim : Sim := { npcs, players, rng := UnifiedRandom.seed (num c "seed") }
  let mut t := t
  let name := str (c.getObjValD "name")
  for k in [1:frames.size] do
    let nat := frames[k]!
    unless (nat.getObjValD "fail").isNull do throw s!"{name} frame {k}: native failed {(nat.getObjValD "fail").compress}"
    match (updateTownSlots w slots.toList).run sim with
    | .error (.error e) => throw s!"{name} frame {k}: Lean error {e}"
    | .error (.boundary kind detail) =>
      -- the original must enter the same state in this frame
      match kind with
      | .attack st =>
        let ok := (arr (nat.getObjValD "npcs")).any fun v => (f32 (arr v)[14]!) == Float32.ofInt st
        unless ok do throw s!"{name} frame {k}: Lean boundary {detail}; native has no NPC in ai[0] = {st}"
      | .emote => pure ()
      | _ => pure ()
      t := (t.add s!"boundary {repr kind}").add "frames" (k - 1)
      return t.add "frame cases"
    | .ok ((), s') => sim := s'
    -- every field of every town slot
    let natNpcs := arr (nat.getObjValD "npcs")
    for (slot, v) in slots.zip natNpcs do
      let mine := stateOf sim.npcs[slot]!
      let theirs := arr v
      for fi in [0:mine.size] do
        unless mine[fi]! == theirs[fi]! do
          throw s!"{name} frame {k} npc {slot}: {fieldNames[fi]!} Lean {mine[fi]!.compress} native {theirs[fi]!.compress}"
    unless rngHash sim.rng == str (nat.getObjValD "rand") do throw s!"{name} frame {k}: Main.rand Lean {rngHash sim.rng} native {(nat.getObjValD "rand").compress}"
    unless toJson sim.gravity.toBits.toNat == nat.getObjValD "gravity" do throw s!"{name} frame {k}: NPC.gravity"
    let natTiles := arr (nat.getObjValD "tiles")
    for ((x, y), v) in watch.zip natTiles do
      let tl := tileNow w sim x y
      let e := arr v
      let act := tl.id.isSome
      let mine : Array Json := #[toJson act, toJson (if act then ((tl.id.getD 0).toNat : Int) else (-1 : Int)),
        toJson ((tl.frame.map (·.1)).getD 0), toJson ((tl.frame.map (·.2)).getD 0)]
      unless mine == e do throw s!"{name} frame {k}: tile ({x}, {y}) Lean {(toJson mine).compress} native {v.compress}"
  return (t.add "frames" (frames.size - 1)).add "frame cases"

def healCase (s : Survey) (c out : Json) (t : Tally) : Except String Tally := do
  let name := str (c.getObjValD "name")
  unless (out.getObjValD "error").isNull do throw s!"{name}: native error {(out.getObjValD "error").compress}"
  let wb := out.getObjValD "walletBefore"
  let item (j : Json) : OriginalMerchantShop.ShopItem :=
    let e := arr j; { type := (jnum e[0]!).toNat.toUInt16, stack := jnum e[1]!, maxStack := jnum e[2]!, value := jnum e[3]! }
  let wallet : OriginalMerchantShop.Wallet := { inventory := (arr (wb.getObjValD "inventory")).map item, banks := (arr (wb.getObjValD "banks")).map fun b => (arr b).map item }
  let maxBuffs := (num s.json "maxBuffs").toNat
  let mut buffs : Array (Int × Int) := Array.replicate maxBuffs (0, 0)
  let given := arr (c.getObjValD "buffs")
  for k in [0:given.size] do buffs := buffs.set! k (jnum (arr given[k]!)[0]!, jnum (arr given[k]!)[1]!)
  let fl := c.getObjValD "world"
  let deb := set s "debuff"; let ncr := set s "nurseCannotRemoveDebuff"
  let nw : NurseWorld := { debuff := fun b => deb.contains b, nurseCannotRemoveDebuff := fun b => ncr.contains b, buffCount := num s.json "buffCount", downedBoss1 := jb (fl.getObjValD "downedBoss1"), downedBoss2 := jb (fl.getObjValD "downedBoss2"), downedBoss3 := jb (fl.getObjValD "downedBoss3"), downedQueenBee := jb (fl.getObjValD "downedQueenBee"), downedMechBossAny := jb (fl.getObjValD "downedMechBossAny"), downedPlantBoss := jb (fl.getObjValD "downedPlantBoss"), downedGolemBoss := jb (fl.getObjValD "downedGolemBoss"), hardMode := jb (fl.getObjValD "hardMode") }
  let p : Patient := { statLife := num c "life", statLifeMax2 := num c "lifeMax", buffs, wallet, discountAvailable := jb (c.getObjValD "discount") }
  let r := pressNurseHeal nw p (UnifiedRandom.seed (num c "seed"))
  let chk (what : String) (mine theirs : Json) : Except String Unit :=
    unless mine == theirs do throw s!"{name}: {what} Lean {mine.compress} native {theirs.compress}"
  chk "cost" (toJson r.cost) (out.getObjValD "cost")
  chk "statLife" (toJson r.patient.statLife) (out.getObjValD "life")
  chk "dialog" (toJson r.dialog) (out.getObjValD "dialog")
  chk "buffs" (toJson (r.patient.buffs.map fun (a, b) => #[a, b])) (out.getObjValD "buffs")
  chk "rand" (toJson (rngHash r.rng)) (out.getObjValD "rand")
  chk "HealEffect" (toJson (r.healEffect.toArray)) (out.getObjValD "healEffect")
  chk "HandleNurseService" (toJson (if r.paid then #[r.cost] else #[])) (out.getObjValD "nurseService")
  let dump (a : Array OriginalMerchantShop.ShopItem) : Json := toJson (a.map fun i => #[(i.type.toNat : Int), i.stack])
  let natDump (j : Json) : Json := toJson ((arr j).map fun e => #[jnum (arr e)[0]!, jnum (arr e)[1]!])
  chk "inventory" (dump r.patient.wallet.inventory) (natDump (out.getObjValD "invAfter"))
  for (b, nb) in r.patient.wallet.banks.zip (arr (out.getObjValD "banksAfter")) do chk "bank" (dump b) (natDump nb)
  return t.add (if r.paid then "heal paid" else "heal refused")

def surveyCase (s : Survey) (t : Tally) : Except String Tally := do
  let natShops := (arr (s.json.getObjValD "shops")).map fun e => (jnum (arr e)[0]!, (jnum (arr e)[1]!).toNat)
  unless natShops.toList == shops do throw s!"NPCInteractions shop table differs: native {natShops}"
  return t.add "survey"

/-- Lines of a corpus file. A `.gz` corpus (how leafkit stores them) is streamed through `/usr/bin/gzip -dc`;
a failed decompression is an error, never a short corpus (same as leafkit templates/Replay.lean). -/
def corpusLines (path : String) : IO (Array String) := do
  unless path.endsWith ".gz" do return (← IO.FS.lines path)
  let child ← IO.Process.spawn { cmd := "/usr/bin/gzip", args := #["-dc", "--", path], stdin := .null, stdout := .piped }
  let mut out : Array String := #[]
  repeat
    let l ← child.stdout.getLine
    if l.isEmpty then break
    out := out.push ((l.replace "\n" "").replace "\r" "")
  let rc ← child.wait
  unless rc == 0 do throw (IO.userError s!"gzip -dc {path} exited {rc}")
  return out

def main (args : List String) : IO UInt32 := do
  for path in args do
    let lines := (← corpusLines path).filter (fun l => !l.all Char.isWhitespace)
    let recs ← lines.mapM fun l => IO.ofExcept (Json.parse l)
    let some sv := recs.find? (fun r => str ((r.getObjValD "in").getObjValD "kind") == "survey")
      | IO.eprintln "FIRST MISMATCH record 0: no survey record"; return 1
    let so := sv.getObjValD "out"
    let s : Survey := { json := so, types := (arr (so.getObjValD "types")).foldl (init := {}) fun m d => m.insert (num d "type") d }
    let mut t : Tally := {}
    for r in recs do
      let c := r.getObjValD "in"
      let out := r.getObjValD "out"
      let res := match str (c.getObjValD "kind") with
        | "survey" => surveyCase s t
        | "frames" => framesCase s c out t
        | "heal" => healCase s c out t
        | k => .error s!"unknown kind {k}"
      match res with
      | .ok t' => t := t'
      | .error e =>
        IO.eprintln s!"FIRST MISMATCH record {num r "i"}: {e}; input {(c.getObjValD "name").compress}"
        return 1
    let parts := (t.counts.toList.map fun (k, n) => s!"{k} {n}").toArray.qsort (· < ·)
    IO.println s!"PASS {String.intercalate ", " parts.toList}"
  return 0
