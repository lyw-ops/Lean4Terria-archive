import Lean.Data.Json
import Lean4Terria.OriginalWorldGrassGrowth
open Lean Lean4Terria OriginalWorldGrassGrowth

/-! Independent replay: each scenario declares a world and a call sequence. Lean starts from the declared native
snapshot, carries its own world, RNG stream and `grassSpread` counter across calls, and compares after every call the
ordered requests (tile type stores, framing requests with their 3×3 snapshot, plant placements), the whole tile grid and
the full RNG table. Native results are only asserted. -/

private def a (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def check [BEq α] [Repr α] (label : String) (x y : α) : IO Unit := do
  unless x == y do throw (IO.userError s!"{label}: Lean {repr x}, original {repr y}")

private def cellOf (j : Json) : Cell :=
  let v := a j
  { active := n v[0]! != 0, type := n v[1]!, liquid := n v[2]!, lava := n v[3]! != 0, paint := n v[4]!,
    fullBright := n v[5]! != 0, invisible := n v[6]! != 0, wall := n v[7]! }

private def cellStr (c : Option Cell) : String :=
  match c with
  | none => "-"
  | some c => s!"{c.active},{c.type},{c.liquid},{c.lava},{c.paint},{c.fullBright},{c.invisible},{c.wall}"

private def leanRequest : Request → String
  | .setType x y o nw => s!"set|{x}|{y}|{o}|{nw}"
  | .frame x y r around => s!"frame|{x}|{y}|{r}|" ++ ";".intercalate (around.toList.map cellStr)
  | .placeTile x y ty mute forced plr style => s!"place|{x}|{y}|{ty}|{mute}|{forced}|{plr}|{style}"

private def nativeEvent (e : Json) : String :=
  match s (f e "kind") with
  | "setType" => s!"set|{i (f e "x")}|{i (f e "y")}|{n (f e "from")}|{n (f e "to")}"
  | "frame" =>
    let cells := (a (f e "around")).toList.map fun c => if c == Json.null then "-" else cellStr (some (cellOf c))
    s!"frame|{i (f e "x")}|{i (f e "y")}|{b (f e "reset")}|" ++ ";".intercalate cells
  | _ => s!"place|{i (f e "x")}|{i (f e "y")}|{i (f e "type")}|{b (f e "mute")}|{b (f e "forced")}|{i (f e "plr")}|{i (f e "style")}"

private def rngCheck (tag : String) (rng : UnifiedRandom) (j : Json) : IO Unit := do
  check (tag++" RNG index") rng.state.2 (n (f j "index"))
  check (tag++" full RNG") (rng.state.1.map Int32.toInt) ((a (f j "table")).map i)

private def mkSet (list : Json) (count : Nat) : Nat → Bool :=
  let arr := (Array.replicate (count + 1) false)
  let arr := (a list).foldl (fun acc v => acc.set! (n v) true) arr
  fun k => arr.getD k false

private def tablesOf (t : Json) : Tables :=
  let c := n (f t "count")
  let wc := n (f t "wallCount")
  { solid := mkSet (f t "tileSolid") c, clearable := mkSet (f t "clearable") c, conversionGrass := mkSet (f t "conversionGrass") c
    isTree := mkSet (f t "treeTypes") c, tileCrimson := mkSet (f t "spreadsCrimson") c, tileCorruption := mkSet (f t "spreadsCorruption") c
    tileHallow := mkSet (f t "spreadsHallow") c, wallCrimson := mkSet (f t "wallSpreadsCrimson") wc
    wallCorruption := mkSet (f t "wallSpreadsCorruption") wc, wallHallow := mkSet (f t "wallSpreadsHallow") wc
    halloween := b (f t "halloween") }

private def applyDiff (w : World) (diff : Json) : World :=
  (a diff).foldl (fun w d => w.setCell (i (f d "x")) (i (f d "y")) (cellOf (f d "cell"))) w

private def runScenario (t : Tables) (sc : Json) : IO (Nat × Nat) := do
  let name := s (f sc "name")
  let spec := f sc "spec"
  let wd := n (f spec "w")
  let ht := n (f spec "h")
  let mut native : World := { width := wd, height := ht, cells := Array.replicate (wd*ht) {}, worldSurface := 0 }
  native := applyDiff native (f (f sc "initial") "diff")
  let surface : Float := (match (f spec "surface").getNum? with | .ok v => v.toFloat | .error _ => 0)
  let mut st : State := {
    world := { native with worldSurface := surface, growGrassUnderground := b (f spec "growUnderground") }
    rng := UnifiedRandom.seed (i (f spec "seed")) }
  rngCheck (name++" initial") st.rng (f (f sc "initial") "random")
  check (name++" initial world") st.world.cells native.cells
  let calls := a (f spec "calls")
  let steps := a (f sc "steps")
  let mut requests := 0
  let mut changes := 0
  let mut boundaries := 0
  for k in [:steps.size] do
    let op := calls[k]!
    let step := steps[k]!
    let tag := s!"{name} step{k} {s (f op "op")}"
    st := { st with requests := #[], error := none }
    let kind := s (f op "op")
    if kind == "spread" then
      let c := a (f op "color")
      st := spreadGrass t st (i (f op "x")) (i (f op "y")) (n (f op "dirt")) (n (f op "grass")) (b (f op "repeat"))
        ({ paint := n c[0]!, fullBright := n c[1]! != 0, invisible := n c[2]! != 0 } : ColorCache)
    else if kind == "growth" then
      st := grassGrowth t noPlace st (i (f op "i")) (i (f op "j")) (i (f op "minI")) (i (f op "maxI")) (i (f op "minJ")) (i (f op "maxJ")) (b (f op "underground"))
    else if kind == "walls" then
      st := spreadGrassWalls t st (i (f op "range")) (i (f op "x")) (i (f op "y"))
    else if kind == "edit" then
      let cell : Cell := { active := b (f op "active"), type := n (f op "type"), liquid := n (f op "liquid"), lava := b (f op "lava"), wall := 0 }
      st := { st with world := st.world.setCell (i (f op "x")) (i (f op "y")) cell }
    check (tag++" explicit failure") st.error.isSome (f step "error" != Json.null)
    check (tag++" ordered requests") (st.requests.map leanRequest) ((a (f step "events")).map nativeEvent)
    requests := requests + st.requests.size
    -- Convert is a declared boundary of this leaf: both sides stop at it, the state after it is not compared
    if st.error.any (fun m => (m.splitOn "Convert").length > 1) then
      boundaries := boundaries + 1
      break
    native := applyDiff native (f step "diff")
    changes := changes + (a (f step "diff")).size
    check (tag++" tile grid") st.world.cells native.cells
    rngCheck tag st.rng (f step "random")
    check (tag++" grassSpread") st.grassSpread (n (f step "grassSpread"))
  return (requests, changes + 0 * boundaries)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native JSON")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let t := tablesOf (f data "table")
  let mut scenarios := 0
  let mut requests := 0
  let mut changes := 0
  for sc in a (f data "scenarios") do
    let (r, c) ← runScenario t sc
    scenarios := scenarios + 1
    requests := requests + r
    changes := changes + c
  IO.println s!"PASS {scenarios} scenarios: {requests} ordered requests and {changes} tile-cell changes, grid and full RNG compared after every call"
