import Lean4Terria.CultistRitual
import Lean4Terria.Save
open Lean4Terria Lean4Terria.CultistRitual

def emptyRoom : World := ⟨180,300,⟨Array.replicate (180 * 300) Tile.air.code⟩⟩
def entrance : TilePos := ⟨64,80⟩
def offsets : Array Int := #[-10,-6,6,10]
def floorFixture (n : Nat) : World := Id.run do
  let mut world := emptyRoom
  for j in [:offsets.size] do
    let col := 64 + offsets[j]!
    let row : Int := 68 + ((n / (j + 1) + 7 * j) % 17 : Nat)
    if (n + j * 13) % 19 == 0 then continue
    world := world.setTile ⟨col,row⟩ (if (n + j) % 3 == 0 then .platform else .stone)
    if (n+j) % 3 == 1 then world := world.setTile ⟨col - 1,row - 1⟩ .stone
    if (n+j) % 7 == 0 then world := world.setTile ⟨col + 1,row - 2⟩ .stone
    if (n+j) % 8 == 0 && row + 4 ≤ 84 then world := world.setTile ⟨col,row + 4⟩ .stone
  return world

def has (n i : Nat) := n / 2^i % 2 == 1

def gateFixture (n : Nat) : World :=
  let w := offsets.zipIdx.foldl (fun world (dx,j) =>
    if j == 3 && has n 7 then world else
      world.setTile ⟨64 + dx,80⟩ (if j == 1 then .platform else .stone)) emptyRoom
  if has n 6 then w.setTile ⟨64,73⟩ .stone else w

def positions (result : Option (Array TilePos)) : Array Int :=
  match result with
  | none => #[0]
  | some points => #[1] ++ points.flatMap (fun p => #[p.x,p.y])

def compare (line : String) : Bool := Id.run do
  let parts := (line.splitOn ",").toArray
  let nums := (parts.extract 1 parts.size).map (·.toInt?.getD 0)
  let n := nums[0]!.toNat
  let b (i : Nat) := nums[i]! == 1
  match parts[0]! with
  | "F" => return positions (checkFloor (floorFixture n) ⟨64,73⟩) == nums.extract 1 nums.size
  | "S" =>
    let clock : Clock := ⟨if has n 3 then 10 else 0,0⟩
    let progress : Progress := ⟨has n 0,has n 1,has n 2,has n 4⟩
    let players : Array PlayerBounds := if has n 8 then #[⟨1024,1280,20,42⟩] else #[]
    let actual := trySpawning (gateFixture n) entrance clock progress players (has n 5)
    return (actual.map (fun p => #[1,p.tabletX,p.tabletBottomY])).getD #[0] == nums.extract 1 nums.size
  | "P" =>
    let x := 1032 + ((n % 72 : Nat) : Int) * 32 - 1152
    let y : Int := 1280 + ((n / 72 : Nat) : Int) * 720 - 1440
    let f (v : Int) := (Int32.ofInt v).toFloat32
    let p : PlayerBounds := ⟨f x + f (n % 3 : Nat) * 0.25, f y + f ((n % 5 : Nat) - (2 : Int)) * 0.25,20,42⟩
    return (p.seesSpawn ⟨58,80⟩ || p.seesSpawn ⟨70,80⟩) == b 1
  | "C" =>
    let clock : Clock := ⟨nums[0]!, nums[1]!.toNat⟩
    let (result, attempt) := clock.advance nums[2]!.toNat (b 3)
    return result.delay == nums[4]! && result.recheck == nums[5]!.toNat && attempt == (result.recheck == 600 && clock.recheck ≤ nums[2]!.toNat && result.delay == 0)
  | _ => return false

def main (args : List String) : IO Unit := do
  let lines := ((← IO.FS.readFile args[0]!).splitOn "\n").filter (!·.isEmpty)
  let diffs := lines.filter (!compare ·)
  IO.println s!"{lines.length - diffs.length}/{lines.length} native ritual comparisons matched"
  if !diffs.isEmpty then throw (IO.userError s!"Examples {repr (diffs.take 12)}")
  if let some file := args[1]? then
    let saved ← IO.ofExcept ((← Save.read (System.FilePath.mk file)).mapError IO.userError)
    let layout := dungeonLayout saved.seed
    let point : TilePos := ⟨layout.oldMan.x,layout.oldMan.y+1⟩
    IO.println s!"Compact entrance {repr point}, original floor rule says {repr (checkFloor saved.world ⟨point.x,point.y-7⟩)}."
    IO.println s!"Compact ritual spawn {repr (trySpawning saved.world point ⟨0,0⟩ ⟨true,true,true,false⟩ #[])}."
