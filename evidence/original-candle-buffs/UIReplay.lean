import Lean.Data.Json
import Lean4Terria.OriginalPlayerBuffBar
import Lean4Terria.OriginalResidentText
open Lean Lean4Terria
open OriginalPlayerBuffBar
private def arr (j : Json) := j.getArr?.toOption.getD #[]
private def int (j : Json) := j.getInt?.toOption.getD 0
private def nat (j : Json) := (int j).toNat
private def str (j : Json) := j.getStr?.toOption.getD ""
private def flag (j : Json) := j.getBool?.toOption.getD false
private def field := Json.getObjValD
private def check [BEq α] [Repr α] (label : String) (a b : α) : IO Unit := do
  unless a == b do throw (IO.userError s!"{label}: Lean {repr a}, native {repr b}")
private def sprite (actual : OriginalForestChatLayout.Sprite) (expected : Json) : IO Unit := do
  check "texture" actual.tex (str (field expected "texture"))
  let values := (field expected "values").getObjValD
  let a := #[actual.sourceX,actual.sourceY,actual.sourceW,actual.sourceH,actual.destX,actual.destY,
    actual.destW,actual.destH,actual.originX,actual.originY,actual.rotSin,actual.rotCos,actual.depth]
  let names := #["sourceX","sourceY","sourceW","sourceH","destinationX","destinationY","destinationW","destinationH","originX","originY","rotationSin","rotationCos","depth"]
  for i in [:names.size] do check names[i]! a[i]!.toBits (nat (values names[i]!)).toUInt32
  check "color/effects" (actual.color,actual.effects) ((nat (values "color")).toUInt32,nat (values "effects"))
private def text (a : Text) (j : Json) : IO Unit := do
  check "text string/font/kind" (a.text,a.font,a.shadow) (str (field j "text"),str (field j "font"),str (field j "kind") == "shadow")
  let pos := arr (field j "position")
  let scale := arr (field j "scale")
  check "text position" (a.x.toBits,a.y.toBits) ((nat pos[0]!).toUInt32,(nat pos[1]!).toUInt32)
  check "text scale" (a.scale.toBits,a.scale.toBits) ((nat scale[0]!).toUInt32,(nat scale[1]!).toUInt32)
  check "text color" a.color.packed (nat (field j "rgba")).toUInt32
  check "text rotation" (0 : UInt32) (nat (field j "rotation")).toUInt32
  check "text origin" ((arr (field j "origin")).map nat) #[0,0]
  if a.shadow then
    check "shadow width/spread" ((nat (field j "maxWidth")).toUInt32,(nat (field j "spread")).toUInt32)
      ((-1 : Float32).toBits,(2 : Float32).toBits)
  else
    check "text depth/effects" (nat (field j "depth"),nat (field j "effects")) (0,0)

def main (args : List String) : IO Unit := do
  let (path,fonts,assembly) ← match args with
    | [path,fonts] => pure (path,fonts,none)
    | [path,fonts,assembly] => pure (path,fonts,some assembly)
    | _ => throw (IO.userError "native JSON, fonts directory, and optional installed Terraria.exe required")
  let j ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let mouse := OriginalForestChatLayout.Font.parse "Fonts/Mouse_Text" (← IO.FS.readFile (fonts++"/Mouse_Text.txt"))
  let stack := OriginalForestChatLayout.Font.parse "Fonts/Item_Stack" (← IO.FS.readFile (fonts++"/Item_Stack.txt"))
  let metadata := (arr (field j "metadata")).map fun m =>
    ({ id := nat (field m "id"),name := str (field m "name"),description := str (field m "description"),
       debuff := flag (field m "debuff"),noTime := flag (field m "noTime") } : Buff)
  -- Older captures predate the explicit Language.GetTextValue key records.
  -- Their Lang.GetBuffName/Description values remain localization inputs.
  let legacyLanguage := metadata.foldl (init := ({} : Std.HashMap String String)) fun m buff =>
    let key := match buff.id with
      | 2 => "Regeneration" | 23 => "Cursed" | 24 => "OnFire" | 48 => "Honey" | 396 => "ManaHeat" | _ => ""
    (m.insert ("BuffName." ++ key) buff.name).insert ("BuffDescription." ++ key) buff.description
  let language := (arr (field j "keys")).foldl (init := legacyLanguage) fun m v =>
    let key := str (field v "key")
    (m.insert ("BuffName." ++ key) (str (field v "name"))).insert ("BuffDescription." ++ key) (str (field v "description"))
  let registered ← if let some assembly := assembly then do
      let dictionary ← IO.ofExcept ((OriginalResidentText.load (← IO.FS.readBinFile assembly)).mapError reprStr)
      pure (priorityBuffs fun key => (dictionary.raw? key).getD key)
    else pure (priorityBuffs fun key => language.getD key key)
  for expected in metadata do
    let some actual := registered.find? (·.id == expected.id)
      | throw (IO.userError s!"production priorityBuffs has no native Buff {expected.id}")
    check s!"production metadata {expected.id}" (actual.name,actual.description,actual.debuff,actual.noTime)
      (expected.name,expected.description,expected.debuff,expected.noTime)
  let catalog : Catalog := { mouseText := mouse,itemStack := stack,buffs := registered }
  let mut sprites := 0
  let mut texts := 0
  let mut frames := 0
  for scenario in arr (field j "result") do
    let initial := field scenario "initial"
    let mut state : State := { alpha := (arr (field initial "alpha")).map fun v => Float32.ofBits (nat v).toUInt32 }
    let mut types := (arr (field initial "types")).map nat
    let mut times := (arr (field initial "times")).map int
    for row in arr (field scenario "rows") do
      let label := s!"{str (field scenario "name")}/{frames}"
      let before := field row "before"
      let input : Input := {
        types,times,inventory := flag (field row "inventory"),equipPage := nat (field row "equipPage")
        mouseX := int (field row "mx"),mouseY := int (field row "my")
        right := flag (field row "right"),rightRelease := flag (field row "release")
        screenWidth := int (field row "width"),screenHeight := int (field row "height")
        mapStyle := nat (field row "mapStyle"),mapOffset := int (field row "mapOffset")
        honeyWet := flag (field row "honeyWet"),thickMouse := flag (field row "thickMouse")
        holdingItem := flag (field row "holdingItem"),mouseTextColor := nat (field row "color")
        manaHeat := if (row.getObjVal? "manaHeat").isOk then Float32.ofBits (nat (field row "manaHeat")).toUInt32 else 1 }
      try
        check "continuous entry alpha" (state.alpha.map Float32.toBits) ((arr (field before "alpha")).map (fun v => (nat v).toUInt32))
        check "continuous entry slots" (types,times) ((arr (field before "types")).map nat,(arr (field before "times")).map int)
        let output ← IO.ofExcept (frame catalog state input)
        let after := field row "after"
        check "alpha" (output.state.alpha.map Float32.toBits) ((arr (field after "alpha")).map (fun v => (nat v).toUInt32))
        check "buff slots" (output.types,output.times) ((arr (field after "types")).map nat,(arr (field after "times")).map int)
        check "mouse interface" output.mouseInterface (flag (field after "mouseInterface"))
        let events := (arr (field row "events")).map fun e =>
          if str (field e "kind") == "remove" then Event.removeBuff (nat (field e "slot")) else Event.menuTick
        check "cancel/sound events" output.events events
        let draws := arr (field row "sprites")
        let labels := arr (field row "texts")
        check "sprite count" output.sprites.size draws.size
        let firstTooltip := (draws.findIdx? (fun s => (str (field s "texture")).startsWith "Fonts/Mouse_Text")).getD draws.size
        check "body/tooltip layer boundary" output.tooltipStart firstTooltip
        check "text count" output.texts.size labels.size
        for i in [:draws.size] do
          try sprite output.sprites[i]! draws[i]!
          catch e => throw (IO.userError s!"sprite {i}: {e}")
        for i in [:labels.size] do text output.texts[i]! labels[i]!
        state := output.state
        types := output.types
        times := output.times
        sprites := sprites + draws.size
        texts := texts + labels.size
        frames := frames + 1
      catch e => throw (IO.userError s!"{label}: {e}")
  for d in arr (field j "durations") do check "duration" (duration (int (field d "ticks"))) (str (field d "text"))
  IO.println s!"PASS {(arr (field j "result")).size} scenarios, {frames} continuous UI frames, {sprites} sprites (16 fields), {texts} font calls"
