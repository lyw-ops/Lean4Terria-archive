import Lean.Data.Json
import Lean4Terria.OriginalWorldTimePhase
open Lean Lean4Terria OriginalWorldTimePhase
private def a (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def num (j : Json) := Float32.ofBits (n j).toUInt32
private def check [BEq α] [Repr α] (label : String) (x y : α) : IO Unit := do
  unless x == y do throw (IO.userError s!"{label}: Lean {repr x}, original {repr y}")
private def rngCheck (tag : String) (rng : UnifiedRandom) (j : Json) : IO Unit := do
  check (tag++" RNG index") rng.state.2 (n (f j "index"))
  check (tag++" full RNG") (rng.state.1.map Int32.toInt) ((a (f j "table")).map i)

private def scalar (j : Json) : Float := (j.getNum?.toOption.map (·.toFloat)).getD 0
private def f64 (j : Json) : Float := Float.ofBits (n (f j "bits")).toUInt64
private def f32 (j : Json) : Float32 := Float32.ofBits (n (f j "bits")).toUInt32
private def npc (j : Json) : Npc := {
  index:=n (f j "index"),typeId:=n (f j "typeId"),active:=b (f j "active"),town:=b (f j "town"),
  boss:=b (f j "boss"),homeless:=b (f j "homeless"),aiStyle:=i (f j "aiStyle"),townPet:=b (f j "townPet")}
private def npcs (snapshot : Json) : Array Npc :=
  (a (f snapshot "npcs")).foldl (init:=Array.replicate 200 ({index:=0,typeId:=0,active:=false,town:=false,boss:=false,homeless:=true,aiStyle:=0,townPet:=false} : Npc)) fun out j =>
    if n (f j "index") < out.size then out.set! (n (f j "index")) (npc j) else out
private def context (x environment : Json) : Context := {
  netMode := i (f x "net")
  worldUpdateRate := if f environment "worldUpdateRate" == Json.null then 1 else i (f environment "worldUpdateRate")
  worldWidth := 4200
  worldSurface := if b (f x "surface") then 350 else 50
  rockLayer := 600
  spawnTileY := 0
  dungeonX := 0
  dungeonY := 0
  players := #[{
    index := 1
    active := true
    dead := false
    lifeMax := i (f x "life")
    lifeMax2 := i (f x "life")
    defense := i (f x "defense")
    y := (scalar (f x "playerY")).toFloat32
    zoneSnow := b (f x "snow")
    townNPCs := 0
    canSpawnEnemiesNear := true }]

  npcs := ((a (f x "townTypes")).mapIdx fun slot kind => ({
    index:=slot,typeId:=n kind,active:=true,town:=true,boss:=false,
    homeless:=if f x "homeless" == Json.null then true else b (f x "homeless"),aiStyle:=7,townPet:=false} : Npc)).foldl
    (init:=Array.replicate 200 ({index:=0,typeId:=0,active:=false,town:=false,boss:=false,homeless:=true,aiStyle:=0,townPet:=false} : Npc)) fun result npc => result.set! npc.index npc
  progress := {slimeKing:=b (f x "king"),evil:=b (f x "evil"),eye:=b (f x "eyeDown"),deerclops:=b (f x "deerDown")}
  hardMode := b (f x "hard")
  anniversary := b (f x "anniversary")
  good := b (f x "good")
  remix := b (f x "remix")
  drunk := false
  crimson := false
  surface := b (f x "surface")
  lowTiles := b (f x "low")
  noAltars := false
  altarCount := 0
  shadowOrbSmashed := false
  bossesKeepSpawning := false
  mechdusa := false
  dd2 := false
  lunarApocalypse := false
  moonLordCountdown := 0
  anyDanger := false
  infected := false
  vampire := false
  forceHalloweenForever := false
  forceXmasForever := false
  npcTypeCount := 697
  xmasCalendar := some {month:=n (f (f environment "calendar") "month"),day:=n (f (f environment "calendar") "day")}
  halloweenCalendar := some {month:=n (f (f environment "calendar") "month"),day:=n (f (f environment "calendar") "day")}
  logGrid := some {width:=4200,height:=1200,tileAt:=fun _ _ => {}}
  bestiaryCompletion := none }

private def initial (x : Json) : State := {
  world := {
    clock:={time:=scalar (f x "time"),dayTime:=b (f x "day"),moonPhase:=n (f x "moon")}
    rain := {
      active := b (f x "rain")
      time := i (f x "rainTime")
      strength := (scalar (f x "rainStrength")).toFloat32
      oldStrength := (scalar (f x "rainStrength")).toFloat32
      cloudBackgroundActive := -1000
      clouds := 70 }
    slime := {
      active := b (f x "slime")
      time := scalar (f x "slimeTime")
      kills := 17
      warningTime := i (f x "warning") }
    sandstorm := {
      active := b (f x "sand")
      timeLeft := i (f x "sandTime")
      severity := (scalar (f x "severity")).toFloat32
      intendedSeverity := (scalar (f x "intended")).toFloat32 }

    random:=UnifiedRandom.seed (i (f x "seed"))}
  critters := ⟨0,0,0,0,0⟩
  spawnEye := b (f x "spawnEye")
  spawnHardBoss := i (f x "spawnHardBoss")
  spawnMeteor := b (f x "spawnMeteor")
  checkForSpawns := i (f x "check")
  townCanSpawn := Array.replicate 697 false
  party := {cooldown:=i (f x "partyCooldown")}
  lanterns := {manual:=b (f x "lantern"),nextNight:=b (f x "nextLantern")}
  dayRate := i (f x "dayRate") }

private def stateCheck (tag : String) (state : State) (j : Json) : IO Unit := do
  check (tag++" clock bits") (state.world.clock.time.toBits,state.world.clock.dayTime,state.world.clock.moonPhase)
    ((f64 (f j "time")).toBits,b (f j "dayTime"),n (f j "moonPhase"))
  rngCheck tag state.world.random (f j "random")
  let world := f j "Terraria.WorldGen"
  check (tag++" scheduled flags") (state.spawnEye,state.spawnHardBoss,state.spawnMeteor,state.prioritizedTown,state.treeShakes,state.meteorShowerCount)
    (b (f world "spawnEye"),i (f world "spawnHardBoss"),b (f world "spawnMeteor"),n (f world "prioritizedTownNPCType"),i (f world "numTreeShakes"),i (f world "meteorShowerCount"))
  let main := f j "Terraria.Main"
  check (tag++" flags/cooldowns") (state.checkForSpawns,state.bloodMoon,state.eclipse,state.sundialCooldown,state.moondialCooldown)
    (i (f main "checkForSpawns"),b (f main "bloodMoon"),b (f main "eclipse"),i (f main "sundialCooldown"),i (f main "moondialCooldown"))
  if f main "_canShowMeteorFall" != Json.null then
    check (tag++" meteor ambience latch") state.canShowMeteorFall (b (f main "_canShowMeteorFall"))
  check (tag++" angler") (state.anglerQuest,state.anglerQuestFinished) (n (f main "anglerQuest"),b (f main "anglerQuestFinished"))
  check (tag++" complete town eligibility table") state.townCanSpawn ((a (f main "townNPCCanSpawn")).map b)
  let npc := f j "Terraria.NPC"
  check (tag++" badger/cake") (state.eyeKilledToday,state.wallKilledToday,state.freeCake)
    (b (f npc "EoCKilledToday"),b (f npc "WoFKilledToday"),b (f npc "freeCake"))
  check (tag++" critter table") #[state.critters.fireFlyChance,state.critters.fireFlyFriendly,state.critters.fireFlyMultiple,state.critters.stinkBugChance,state.critters.butterflyChance]
    (#["fireFlyChance","fireFlyFriendly","fireFlyMultiple","stinkBugChance","butterflyChance"].map fun name => n (f npc name))
  let star := f j "Terraria.Star"
  check (tag++" starfall bits/count") (state.starfallBoost.toBits,state.starFallCount)
    ((f32 (f star "starfallBoost")).toBits,i (f star "starFallCount"))
  let party := f j "Terraria.GameContent.Events.BirthdayParty"
  check (tag++" party") (state.party.genuine,state.party.manual,state.party.cooldown)
    (b (f party "GenuineParty"),b (f party "ManualParty"),i (f party "PartyDaysOnCooldown"))
  if f party "CelebratingNPCs" != Json.null then
    check (tag++" birthday selected slots") state.party.celebrating ((a (f party "CelebratingNPCs")).map n)
  let lantern := f j "Terraria.GameContent.Events.LanternNight"
  check (tag++" lanterns") (state.lanterns.genuine,state.lanterns.manual,state.lanterns.nextNight,state.lanterns.cooldown)
    (b (f lantern "GenuineLanterns"),b (f lantern "ManualLanterns"),b (f lantern "NextNightIsLanternNight"),i (f lantern "LanternNightsOnCooldown"))

private def callMatches (call : Call) (name : String) : Bool :=
  name.contains (match call with
    | .spawnOnPlayer _ _ => "::SpawnOnPlayer("
    | .spawnMechQueen _ => "::SpawnMechQueen("
    | .dropMeteor => "::dropMeteor("
    | .meteorAmbience => "::ForceEntitySpawn("
    | .quickFindHome _ => "::QuickFindHome("
    | .bestiaryReport => "::GetBestiaryProgressReport("
    | .spawnOldMan _ _ => "::NewNPC("
    | .startInvasion _ => "::StartInvasion("
    | .updateTimeRate => "::UpdateTimeRate("
    | _ => "UNOBSERVED")
private def returnedState (state : State) (call : Call) (j : Json) : State := Id.run do
  let r := f j "random"
  let rng : UnifiedRandom := ⟨(a (f r "table")).map (fun j => Int32.ofInt (i j)),n (f r "index")⟩
  let state := {state with world.random:=rng}
  let main := f j "Terraria.Main"
  match call with
  | .quickFindHome _ => return {state with prioritizedTown:=n (f (f j "Terraria.WorldGen") "prioritizedTownNPCType")}
  | .startInvasion _ => return {state with invasionType:=i (f main "invasionType"),invasionDelay:=i (f main "invasionDelay")}
  | .updateTimeRate => return {state with dayRate:=i (f j "dayRate")}
  | _ => return state
private def resultReceipt (call : Call) (value : Json) : Receipt :=
  match call with
  | .dropMeteor => .meteorDropped (b value)
  | .bestiaryReport => .bestiary (f32 (f value "completion"))
  | .spawnOldMan _ _ => .npcSlot (n value)
  | _ => .unit

private def runTrace (path : System.FilePath) : IO Nat := do
  let handle ← IO.FS.Handle.mk path .read
  let data ← IO.ofExcept (Json.parse (← handle.getLine))
  let name := s (f data "name")
  let input := f data "input"
  let environment := f data "environment"
  let mut context := context input environment
  let mut state := initial input
  let mut count := 0
  while true do
    let line ← handle.getLine
    if line.isEmpty then break
    if line.trimAscii.toString.isEmpty then continue
    let row ← IO.ofExcept (Json.parse line)
    let tag := s!"{name}/{count}"
    stateCheck (tag++" before") state (f row "before")
    let entry := state.world.clock.time
    state := {state with world.clock.time:=entry+(i (f input "dayRate")).toFloat}
    let mut out ← IO.ofExcept (advance state context entry)
    let events := a (f row "calls")
    let mut eventIndex := 0
    while out.pending.isSome do
      let some pending := out.pending | throw (IO.userError "impossible: absent pending")
      if eventIndex+1 ≥ events.size then throw (IO.userError s!"{tag}: missing real callee for {repr pending.call}")
      let before := events[eventIndex]!
      let after := events[eventIndex+1]!
      check (tag++" actual callee entry") (s (f before "kind"),callMatches pending.call (s (f before "name"))) ("beforeCall",true)
      check (tag++" actual callee return") (s (f after "kind"),s (f after "name")) ("afterCall",s (f before "name"))
      stateCheck (tag++" callee prefix") out.state (f before "state")
      let afterCallee := returnedState out.state pending.call (f after "state")
      context := {context with npcs:=npcs (f after "state")}
      out ← IO.ofExcept (resume pending afterCallee context (resultReceipt pending.call (f after "value")))
      eventIndex := eventIndex+2
    check (tag++" all boundary callees consumed") eventIndex events.size
    check (tag++" phase completed") out.complete true
    state := out.state
    stateCheck (tag++" after") state (f row "after")
    check (tag++" tile718") state.blockLight718 (b (f (f row "after") "blockLight718"))
    count := count+1
  IO.println s!"PASS {name}: {count} independent phase steps, complete56 RNG /697 eligibility flags /Float bits"
  return count

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native JSON")
  let paths := (← IO.FS.lines path)
  let mut count := 0
  for trace in paths do count := count+(← runTrace trace)
  IO.println s!"PASS total {count} persistent original phase trace comparisons"
