import Lean.Data.Json
import Lean4Terria.OriginalStorageRename
import Lean4Terria.OriginalWorld

/-! Replays the original 1.4.5.8 rename results in Lean.
usage: lake env lean --run CheckRename.lean <dir>
  <dir>/results/text.json (+ text_blind_*.json)   trim, typing frames, chat tags, submit / cancel
  <dir>/data/legacy/rename_*.json                   the eight earlier dresser scenarios
  <dir>/results/wld_saved.json + original_saved.wld every container style, saved and reopened by the original
Writes <dir>/results/lean_written.wld / lean_written.json: the same world with every container renamed by Lean,
for the original to reopen (harness/wld_rename.py d). -/

open Lean Lean4Terria
open OriginalStorageRename

private def str (j : Json) (k : String) : String := (j.getObjValAs? String k).toOption.getD ""
private def nat (j : Json) (k : String) : Nat := (j.getObjValAs? Nat k).toOption.getD 0
private def int (j : Json) (k : String) : Int := (j.getObjValAs? Int k).toOption.getD 0
private def flag (j : Json) (k : String) : Bool := (j.getObjValAs? Bool k).toOption.getD false
private def units (j : Json) (k : String) : Utf16 :=
  ((j.getObjValD k).getArr?.toOption.getD #[]).map fun v => (v.getNat?.toOption.getD 0).toUInt16

structure Tally where
  name : String
  ok : Nat := 0
  total : Nat := 0

def Tally.add (t : Tally) (good : Bool) (what : String) : IO Tally := do
  if !good then IO.println s!"FAIL {t.name}: {what}"
  return { t with ok := t.ok + (if good then 1 else 0), total := t.total + 1 }

def Tally.show (t : Tally) : String := s!"{t.name}: {t.ok}/{t.total}"

private def queued (frame : Json) : Array UInt16 :=
  ((frame.getObjValD "queue").getArr?.toOption.getD #[]).map fun e =>
    ((e.getArrVal? 0).toOption.bind (·.getNat?.toOption)).getD 0 |>.toUInt16

def checkText (path : String) : IO (Array Tally) := do
  let cases ← IO.ofExcept ((Json.parse (← IO.FS.readFile path)).bind (·.getArr?))
  let mut trim : Tally := { name := "TrimUserString" }
  let mut frames : Tally := { name := "GetInputText + set_Text frames" }
  let mut tags : Tally := { name := "ParseMessage / Backspace" }
  let mut sub : Tally := { name := "RenameChestSubmit / Cancel" }
  for c in cases do
    let kind := str c "kind"
    let r := c.getObjValD "result"
    if kind == "trim" then
      let got := trimUserString (utf16 (str c "text")) (nat c "n")
      trim ← trim.add (got == utf16 (str r "text") && got.size == nat r "units") s!"{str c "text"} n={nat c "n"}"
    else if kind == "frames" then
      let mut input : TextInput := {}
      let mut text := utf16 (str c "text")
      let steps := ((c.getObjValD "frames").getArr?.toOption.getD #[])
      let results := (r.getArr?.toOption.getD #[])
      for k in [:steps.size] do
        let (next, out) := getInputText input text { queued := queued steps[k]! }
        input := next
        let want := results[k]!
        let trimmed := trimUserString out.text maxLength
        frames ← frames.add (out.text == units want "rawUnits" && out.enter == flag want "enter" &&
          out.escape == flag want "escape" && trimmed == units want "textUnits") s!"{str c "name"} frame {k}"
        text := trimmed
    else if kind == "tags" then
      let text := utf16 (str c "text")
      let (count, last) := parseSummary text
      let expected := if flag r "deleteWhole" then text.extract 0 (text.size - nat r "textOriginalUnits")
        else trimLastCharacter text
      tags ← tags.add (count == nat r "count" && last == utf16 (str r "textOriginal") && backspace text == expected)
        s!"{str c "text"}: count {count} last {ofUtf16 last} backspace {ofUtf16 (backspace text)}"
    else if kind == "submit" || kind == "cancel" then
      let typed := utf16 (str c "npcChatText")
      let state : OriginalStorageRename.State :=
        { editChest := true, npcChatText := typed, defaultChestName := str c "defaultChestName" }
      let (state, fx) := if kind == "submit" then submit state (int c "playerChest") (str c "name") else cancel state
      let name := fx.foldl (fun n e => match e with | .setName _ v => v | _ => n) (str c "name")
      sub ← sub.add (name == str r "name" && state.editChest == flag r "editChest" &&
        ofUtf16 state.npcChatText == str r "npcChatText" && state.blockKey == str r "blockKey")
        s!"{kind} {str c "name"} / {str c "npcChatText"} chest {int c "playerChest"}"
  return #[trim, frames, tags, sub]

/-- The earlier fixtures: dresser 21 (frameX 378), open, set the text, Save or Cancel, reload. -/
def checkLegacy (dir : String) : IO Tally := do
  let mut t : Tally := { name := "earlier dresser fixtures (rename_*.json)" }
  for name in ["utf8_emoji", "long_40", "exactly_20", "surrogate_at_20", "spaces_kept", "cancel",
      "default_name_submitted", "named_then_default_typed"] do
    let j ← IO.ofExcept (Json.parse (← IO.FS.readFile s!"{dir}/data/legacy/rename_{name}.json"))
    let preset := str j "preset_name"
    let (s, _) := openKeyboard {} preset (.dresser 378)
    let prelude := j.getObjValD "after_rename_prelude"
    t ← t.add (s.editChest && ofUtf16 s.npcChatText == str prelude "npcChatText" &&
      s.defaultChestName == str j "defaultChestName") s!"{name} prelude"
    let s := match j.getObjValD "typed" with
      | .str typed => replaceText s typed
      | _ => s
    let before := j.getObjValD "before_action"
    t ← t.add (ofUtf16 s.npcChatText == str before "npcChatText") s!"{name} typed"
    let (s, fx) := if str j "action" == "save" then submit s 21 preset else cancel s
    let saved := fx.foldl (fun n e => match e with | .setName _ v => v | _ => n) preset
    let after := j.getObjValD "after_action"
    t ← t.add (saved == str after "chest_name" && saved == str j "reloaded_name" &&
      s.editChest == flag after "editChest" && ofUtf16 s.npcChatText == str after "npcChatText") s!"{name} result"
  return t

def checkWorld (dir : String) : IO (Array Tally) := do
  let saved ← IO.ofExcept (Json.parse (← IO.FS.readFile s!"{dir}/results/wld_saved.json"))
  let containers := (saved.getObjValD "containers").getArr?.toOption.getD #[]
  let bytes ← IO.FS.readBinFile s!"{dir}/results/original_saved.wld"
  let archive ← IO.ofExcept ((OriginalWorld.decodeArchive bytes).mapError IO.userError)
  let chests ← IO.ofExcept ((archive.readChests).mapError IO.userError)
  let mut titles : Tally := { name := "default titles (all 160 containers)" }
  let mut renames : Tally := { name := "rename + save + reopen (original file read by Lean)" }
  let mut updated := chests
  let mut written : Array (String × Json) := #[]
  let samples := #["Lean 箱", "Ñandú", "🙂🎁", "ABCDEFGHIJKLMNOPQRST", "  pad  ", "", "日本語", "[g:1]"]
  for c in containers do
    let typeId := nat c "type"
    let frameX := nat c "frameX"
    let some tile := ContainerTile.ofTile typeId frameX | continue
    let want := if typeId == 467 && frameX / 36 == 4 then Data.deadMansChest else str c "langValue"
    titles ← titles.add (defaultName tile == want && defaultName tile == str c "default") s!"{typeId} style {nat c "style"}"
    let (s, _) := openKeyboard {} "" tile
    let s := { s with npcChatText := utf16 (str c "typed") }
    let index := nat c "chest"
    let (_, fx) := submit s index ""
    let name := fx.foldl (fun n e => match e with | .setName _ v => v | _ => n) ""
    let fileChest := chests.find? fun ch => ch.x == int c "left" && ch.y == int c "top"
    renames ← renames.add (name == str c "nameAfterSubmit" && name == str c "nameAfterReload" &&
      fileChest.any (·.name == name)) s!"{typeId} style {nat c "style"} typed {str c "typed"}"
    let newName := ofUtf16 (trimUserString (utf16 s!"{samples[index % samples.size]!}{index}") maxLength)
    if let some k := updated.findIdx? (fun ch => ch.x == int c "left" && ch.y == int c "top") then
      updated := updated.modify k fun ch => { ch with name := newName }
      written := written.push (toString index, Json.str newName)
  let out ← IO.ofExcept ((archive.encode archive.terrain (some updated)).mapError IO.userError)
  IO.FS.writeBinFile s!"{dir}/results/lean_written.wld" out
  IO.FS.writeFile s!"{dir}/results/lean_written.json" (Json.mkObj [("names", Json.mkObj written.toList)]).pretty
  return #[titles, renames]

def checkLeanWritten (dir : String) : IO (Option Tally) := do
  let path := s!"{dir}/results/lean_written_reload.json"
  if !(← System.FilePath.pathExists path) then return none
  let rows ← IO.ofExcept ((Json.parse (← IO.FS.readFile path)).bind (·.getArr?))
  let mut t : Tally := { name := "Lean-written names reopened by the original" }
  for r in rows do t ← t.add (str r "expected" == str r "original") s!"chest {nat r "chest"}"
  return some t

def main (args : List String) : IO UInt32 := do
  let dir := args.head!
  let mut all : Array Tally := #[]
  for f in ← System.FilePath.readDir s!"{dir}/results" do
    if f.fileName.startsWith "text" && f.fileName.endsWith ".json" then
      IO.println s!"{f.fileName}:"
      for t in ← checkText f.path.toString do
        IO.println s!"  {t.show}"
        all := all.push t
  let legacy ← checkLegacy dir
  IO.println legacy.show
  all := all.push legacy
  for t in ← checkWorld dir do
    IO.println t.show
    all := all.push t
  if let some t ← checkLeanWritten dir then
    IO.println t.show
    all := all.push t
  let ok := all.foldl (· + ·.ok) 0
  let total := all.foldl (· + ·.total) 0
  IO.println s!"total: {ok}/{total}"
  return if ok == total then 0 else 1
