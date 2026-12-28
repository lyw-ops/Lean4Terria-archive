import Lean4Terria.OriginalSkeletronPresentation
import Lean

open Lean Lean4Terria OriginalSkeletronPresentation

def require (ok : Bool) (message : String) : Except String Unit :=
  unless ok do throw message

def get [FromJson α] (row : Json) (field : String) : Except String α := row.getObjValAs? α field

def cueOf (id : Nat) : MusicCue :=
  if id == 23 then .dungeon else if id == 104 then .skeletron else .outside

def checkChoice (rows : Array Json) : Except String Unit := do
  for row in rows do
    let depth : Int ← get row "depth"
    let z : Bool ← get row "z"
    let width : Nat ← get row "width"
    let height : Nat ← get row "height"
    let surface : Float ← get row "surface"
    let kind : Nat ← get row "type"
    let rawX : Nat ← get row "x"
    let active : Bool ← get row "active"
    let screen : OriginalStarterMelee.Rect := ⟨1640, depth * 16 - 352, 1120, 704⟩
    let centerY := OriginalCollision.single (depth * 16)
    let actor : OriginalCombat.Actor := if kind == 35 || kind == 36 then
      .skeletronPart {
        slot := 10, active, typeId := kind, position := ⟨Float32.ofBits rawX.toUInt32, centerY⟩
        width := if kind == 35 then 80 else 52, height := if kind == 35 then 102 else 52,
        life := 1, lifeMax := 4400, damage := 32, defense := 10, aiStyle := 11, timeLeft := 749 }
      else .savedNpc kind
    let actual := musicCue #[actor] screen z width height surface centerY
    let expected := cueOf (← get row "music")
    require (actual == expected) s!"depth {depth}, dungeon {z}, NPC {kind} active {active}, x {rawX}: got {repr actual}, expected {repr expected}"

structure Counts where
  starts : Nat := 0
  stops : Nat := 0

def checkTrack (label : String) (prev curr : MusicTrack) (counts : Counts) (sample : Json) : Except String Counts := do
  let active := curr.fade > 0
  let starts := counts.starts + (if active && prev.fade ≤ 0 then 1 else 0)
  let stops := counts.stops + (if !active && prev.fade > 0 then 1 else 0)
  let fade : Nat ← get sample "fade"
  let gain : Nat ← get sample "gain"
  let playing : Bool ← get sample "Playing"
  require (curr.fade.toBits == fade.toUInt32) s!"{label} fade {curr.fade.toBits} vs {fade}"
  require (curr.gain.toBits == gain.toUInt32) s!"{label} gain {curr.gain.toBits} vs {gain}"
  require (active == playing && starts == (← get sample "Starts") && stops == (← get sample "Stops"))
    s!"{label} playback and loop restarts"
  return ⟨starts, stops⟩

def checkFrames (rows : Array Json) : Except String Unit := do
  let mut mix : MusicMix := {}
  let mut dungeon : Counts := {}
  let mut boss : Counts := {}
  for i in [:rows.size] do
    let row := rows[i]!
    let cueId : Nat ← get row "music"
    let next := mix.step (cueOf cueId)
    dungeon ← checkTrack s!"frame {i + 1} Dungeon" mix.dungeon next.dungeon dungeon (← get row "dungeon")
    boss ← checkTrack s!"frame {i + 1} Skeletron" mix.skeletron next.skeletron boss (← get row "boss")
    mix := next

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native capture file")
  let json ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let choice : Array Json ← IO.ofExcept (get json "choice")
  let frames : Array Json ← IO.ofExcept (get json "frames")
  IO.ofExcept (checkChoice choice)
  IO.ofExcept (checkFrames frames)
  IO.println s!"Matched {choice.size} native cue selections and {frames.size} two-track frames, including bit-exact gains/fades, playing states, starts and stops."
