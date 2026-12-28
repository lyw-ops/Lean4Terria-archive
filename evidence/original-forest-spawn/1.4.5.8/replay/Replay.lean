import Lean4Terria.OriginalForestSpawn

/-!
Replay of the vanilla 1.4.5.8 natural-spawn captures in `../cases/*.txt` (written by `probe/tolean.py`).

For every captured attempt: seed `Rng` with the attempt's seed, run `OriginalForestSpawn.attempt`
on the captured world and player, and compare with what the original did in the same host run:
the number of `UnifiedRandom` draws, the final 56-entry `SeedArray`, and the NPC `NPC.NewNPC`
produced (netID and `Bottom`), or that none was produced. Attempts the transcription stops on
(`other` / `unsupported`) are counted and not compared; for `other` the original must have spawned
an NPC that is not a slime.

usage: lean --run Replay.lean [--show SEED] CASE.txt ...
-/

open Lean4Terria.OriginalForestSpawn

def int (s : String) : Int := s.toInt?.getD 0
def nat (s : String) : Nat := s.toNat?.getD 0
def f64 (s : String) : Float := Float.ofBits (nat s).toUInt64
def f32 (s : String) : Float32 := Float32.ofBits (nat s).toUInt32

structure Expect where
  seed : Int
  draws : Nat
  spawnedCount : Nat
  netID : Int := 0
  bottom : Int × Int := (0, 0)
  rng : Array Int := #[]
  deriving Inhabited

structure Case where
  world : World
  player : Player
  attempts : Array Expect

def setOf (ws : List String) : Array Bool := Id.run do
  let n := nat ws[0]!
  let mut a := Array.replicate n false
  for i in ws.drop 1 do a := a.set! (nat i) true
  return a

def parse (text : String) : Except String Case := do
  let mut world : Option World := none
  let mut box : Int × Int × Int × Int := (0, 0, 0, 0)
  let mut tiles : Std.HashMap (Int × Int) Tile := {}
  let mut offW : List (String × Bool) := []
  let mut offP : List (String × Bool) := []
  let mut sets : Std.HashMap String (Array Bool) := {}
  let mut npcs : List Int := []
  let mut others := false
  let mut afkW : Int := 300
  let mut afkP : Int := 0
  let mut player : Option Player := none
  let mut atts : Array Expect := #[]
  for line in text.splitOn "\n" do
    let ws := (line.splitOn " ").filter (· ≠ "")
    match ws with
    | "world" :: r =>
      let v := r.toArray
      world := some {
        tile := fun _ _ => none, maxTilesX := int v[0]!, maxTilesY := int v[1]!, worldSurface := f64 v[2]!,
        rockLayer := f64 v[3]!, underworldLayer := int v[4]!, spawnTileX := int v[5]!, sWidth := int v[6]!,
        sHeight := int v[7]!, dayTime := v[8]! == "1", time := f64 v[9]!, windSpeedTarget := f32 v[10]!,
        defaultSpawnRate := int v[11]!, defaultMaxSpawns := int v[12]!, spawnSpaceX := int v[13]!,
        spawnSpaceY := int v[14]!, oceanDistance := int v[15]!, beachDistance := int v[16]!,
        stinkBugChance := nat v[17]!, butterflyChance := nat v[18]!, goldCritterChance := nat v[19]!,
        fairyLog := v[20]! == "1", savedAngler := v[21]! == "1", readyToFindBartender := v[22]! == "1",
        isThereAWorldSurface := v[23]! == "1", expertMode := v[24]! == "1",
        tileSolid := #[], tileSolidTop := #[], wallHouse := #[], inheritTypeOfTileBelow := #[], desertWalls := #[] }
    | ["box", a, b, c, d] => box := (int a, int b, int c, int d)
    | ["afk", v] => afkW := int v
    | ["pafk", v] => afkP := int v
    | "npcs" :: r => npcs := r.map int
    | ["otherplayers", v] => others := v == "1"
    | ["off", n, v] => offW := offW ++ [(n, v == "1")]
    | ["poff", n, v] => offP := offP ++ [(n, v == "1")]
    | "set" :: n :: r => sets := sets.insert n (setOf r)
    | ["tile", x, y, t, a, i, l, lt, w] =>
      tiles := tiles.insert (int x, int y)
        { type := nat t, active := a == "1", inActive := i == "1", liquid := nat l, liquidType := nat lt, wall := nat w }
    | ["player", sWho, sAct, sDead, sPx, sPy, sW, sH, sLuck, sNear, sTown, sHeld] =>
      let pl : Player := { whoAmI := nat sWho, active := sAct == "1", dead := sDead == "1", position := (f32 sPx, f32 sPy), width := int sW, height := int sH, luck := f32 sLuck, nearbyActiveNPCs := f32 sNear, townNPCs := int sTown, heldItem := nat sHeld }
      player := some pl
    | "attempt" :: seed :: draws :: "spawned" :: count :: rest =>
      let e : Expect := { seed := int seed, draws := nat draws, spawnedCount := nat count }
      match rest with
      | [netID, bx, by'] => atts := atts.push { e with netID := int netID, bottom := (int bx, int by') }
      | _ => atts := atts.push e
    | "rng" :: r =>
      if atts.size > 0 then
        let last := atts[atts.size - 1]!
        atts := atts.set! (atts.size - 1) { last with rng := (r.map int).toArray }
    | _ => pure ()
  let some w := world | throw "no world line"
  let some p := player | throw "no player line"
  let get (n : String) : Except String (Array Bool) := match sets.get? n with
    | some a => pure a | none => throw s!"no set {n}"
  let ts ← get "tileSolid"
  let tt ← get "tileSolidTop"
  let wh ← get "wallHouse"
  let ih ← get "inherit"
  let dw ← get "desertWalls"
  let w := { w with tile := boxLookup tiles box, activeNPCTypes := npcs, otherActivePlayers := others, offFlags := offW, afkTimeNeededForNoWormSpawns := afkW, tileSolid := ts, tileSolidTop := tt, wallHouse := wh, inheritTypeOfTileBelow := ih, desertWalls := dw }
  return ⟨w, { p with offFlags := offP, afkCounter := afkP }, atts⟩

def isSlime (netID : Int) : Bool := netID == 1 || netID == -3 || netID == -4 || netID == -7 || netID == -10

def showRect (r : Option Rect) : String :=
  match r with
  | some r => s!"({r.x}, {r.y}, {r.w}, {r.h}) = x {r.left}..{r.right - 1}, y {r.top}..{r.bottom - 1}"
  | none => "-"

def showTrace (seed : Int) (res : Except Stop Outcome) (t : Trace) : IO Unit := do
  IO.println s!"--- seed {seed}: {repr res}"
  IO.println s!"    spawnRate {t.spawnRate}  maxSpawns {t.maxSpawns}"
  IO.println s!"    spawnRect {showRect t.spawnRect}"
  IO.println s!"    safeRect  {showRect t.safeRect}"
  for (p, k) in t.picks.toList.zipIdx do
    IO.println s!"    pick {k + 1}: ({p.x}, {p.y}) ground {p.ground} -> {p.verdict}"
  IO.println s!"    chosen {t.chosen}  screen check rect {showRect t.screenRect}"
  IO.println s!"    groundY {t.groundY}  tileType {t.tileType}  wallType {t.wallType}  waterTile {t.waterTile}  slime {t.slimeChoice}"
  for (d, k) in t.draws.toList.zipIdx do
    IO.println s!"    draw {k + 1}: {d.site} {d.call} -> {d.result}"

def main (args : List String) : IO UInt32 := do
  let (show?, files) := match args with
    | "--show" :: s :: rest => (some (int s), rest)
    | _ => (none, args)
  let mut total := 0
  let mut matched := 0
  let mut mismatched := 0
  let mut others := 0
  let mut otherMismatch := 0
  let mut unsup : Std.HashMap String Nat := {}
  let mut kinds : Std.HashMap String Nat := {}
  for file in files do
    let text ← IO.FS.readFile file
    match parse text with
    | .error e => IO.eprintln s!"{file}: {e}"; return 2
    | .ok c =>
      let mut fm := 0
      let mut fn := 0
      for e in c.attempts do
        total := total + 1
        let (res, t) := attempt c.world c.player (Rng.seed e.seed)
        if show? == some e.seed then showTrace e.seed res t
        let table := t.rng.table.toList.map (·.toInt)
        match res with
        | .ok out =>
          let rngOk := table == e.rng.toList && t.draws.size == e.draws
          let npcOk := match out with
            | .spawned [(ty, x, y)] => e.spawnedCount == 1 && e.netID == ty && e.bottom == (x, y)
            | .spawned l => e.spawnedCount == l.length && (l.head?.map (fun (ty, x, y) => e.netID == ty && e.bottom == (x, y))).getD false
            | _ => e.spawnedCount == 0
          let kind := match out with
            | .spawned l => s!"spawned {l.map (·.1)}"
            | .rateRoll _ => "rejected: Next(spawnRate) != 0"
            | .onScreen _ _ => "rejected: CheckNotSpawningOnScreen"
            | .noSpawnTile => "rejected: no spawn tile in 50 picks"
            | .postCheck w => s!"rejected: PostCheckChosenSpawnTile ({w})"
            | .tooManyNPCs => "rejected: nearbyActiveNPCs >= maxSpawns"
            | .notEligible => "rejected: player not eligible"
            | .noSpawnCycle => "skipped: NPC.noSpawnCycle"
            | .nothing s => s!"no NPC ({s})"
          kinds := kinds.insert kind ((kinds.getD kind 0) + 1)
          if rngOk && npcOk then
            matched := matched + 1; fm := fm + 1
          else
            mismatched := mismatched + 1; fn := fn + 1
            IO.println s!"{file} seed {e.seed}: DIFFERENT  lean {repr out}, {t.draws.size} draws, table {if table == e.rng.toList then "same" else "different"}; original {e.draws} draws, {e.spawnedCount} spawned, netID {e.netID}"
        | .error (.other site what) =>
          others := others + 1
          let k := s!"left the slime path at {site} ({what})"
          unsup := unsup.insert k ((unsup.getD k 0) + 1)
          if e.spawnedCount == 0 || isSlime e.netID then
            otherMismatch := otherMismatch + 1; fn := fn + 1
            IO.println s!"{file} seed {e.seed}: DIFFERENT  lean stopped at {site} ({what}) but the original spawned {e.spawnedCount} × netID {e.netID}"
        | .error (.unsupported why) =>
          others := others + 1
          unsup := unsup.insert why ((unsup.getD why 0) + 1)
      IO.println s!"{file}: {c.attempts.size} attempts, {fm} identical, {fn} different"
  IO.println "compared outcomes:"
  for (k, n) in kinds.toList.mergeSort (fun a b => a.2 ≥ b.2) do IO.println s!"  {n} × {k}"
  IO.println "not compared (the transcription stops):"
  for (k, n) in unsup.toList.mergeSort (fun a b => a.2 ≥ b.2) do IO.println s!"  {n} × {k}"
  IO.println s!"TOTAL attempts {total}, compared {matched + mismatched}, identical {matched}, different {mismatched}, not compared {others} (of which inconsistent with the original's NPC: {otherMismatch})"
  return if mismatched == 0 && otherMismatch == 0 then 0 else 1
