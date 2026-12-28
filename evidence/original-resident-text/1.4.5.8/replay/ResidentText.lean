import Lean4Terria.OriginalResidentText

/-!
Replay of the vanilla 1.4.5.8 en-US text capture `../cases/text.txt` (written by `probe/rt_tolean.py`) against
`Lean4Terria.OriginalResidentText`, which reads the language in place from the `Terraria.exe` given on the command line.

Checked, value for value: the resource set (names, order, lengths), the key set and insertion order, every key's
`UnformattedValue`, `Language.GetTextValue` of every key (base environment) and of every key with a `{` (night,
yoraiz0r, rebound), the `GetValueIfConditionsMet` outcome implied by it, `GenerateInputTag_ForCurrentGamemode` of every
known trigger, `Lang.dialog` of the Guide / Old Man / Help legacy lines, and `NPC.GetChat` of the Old Man (this module's
`oldManChat`) and the Guide (`OriginalForestGuideDialogue.guideChat`) as text, through `Dict.lineText`; and synthetic files
(comments, trailing commas, a repeated key, escapes) read by both the vanilla loader and `Json.file`.

usage: lean --run ResidentText.lean [--mutant NAME] Terraria.exe text.txt
  mutants: no-copy (copy commands not expanded), no-raw-fallback (a failed condition / null variable formats anyway),
  cond-invert ({?X} and {?!X} swapped), no-localize (Mouse1 / Mouse2 left raw), default-bindings (rebinding ignored),
  homeless-false ({Homeless} always false), no-player-name ({PlayerName} null), oldman-and (life && defence)
-/

open Lean4Terria.OriginalResidentText
open Lean4Terria.OriginalForestGuideDialogue (guideChat Line)

def unhex (s : String) : String :=
  if s == "-" then "" else Id.run do
    let cs := s.toList.toArray
    let hexv (c : Char) : Nat := if c.isDigit then c.toNat - 48 else c.toNat - 87
    let mut bytes : ByteArray := .empty
    for i in [0:cs.size / 2] do
      bytes := bytes.push (hexv cs[2 * i]! * 16 + hexv cs[2 * i + 1]!).toUInt8
    return (String.fromUTF8? bytes).getD ""

def nat (s : String) : Nat := s.toNat?.getD 0
def bit (s : String) : Bool := s == "1"

structure EnvCase where
  name : String
  world : World := { playerName := "", worldName := "" }
  kb : Keyboard := {}
  binds : List (String × List String) := []
  usingGamepad : Bool := false
  remix : Bool := false
  tags : Array (String × String × String) := #[]
  texts : Array (String × String) := #[]

/-- The dictionary, built the module's way or with a mutant step. -/
def buildDict (mutant : Option String) (exe : ByteArray) : Except Boundary Dict := do
  if mutant != some "no-copy" then return ← load exe
  let img ← Image.parse exe
  let mut d : Dict := {}
  for r in img.languageFiles do
    let body ← decodeResource r.name (img.resourceBytes r)
    for (cat, kvs) in ← Json.file r.name body do
      for (k, v) in kvs do d ← d.update r.name (cat ++ "." ++ k) v
    d := { d with files := d.files.push (r.name, r.length) }
  return d

/-- `env` with the mutants that change a substitution. -/
def makeEnv (mutant : Option String) (d : Dict) (c : EnvCase) : Env :=
  let kb := if mutant == some "default-bindings" then c.kb
    else { c.kb with bindings := c.binds ++ c.kb.bindings.filter (fun (t, _) => !(c.binds.any (·.1 == t))) }
  let base := env d c.world kb
  fun name =>
    if mutant == some "homeless-false" && name == "Homeless" then some (.bool false)
    else if mutant == some "no-player-name" && name == "PlayerName" then some .null
    else if mutant == some "no-localize" && name.startsWith "InputTrigger" then
      match base name with
      | some (.str s) => some (.str ((s.replace "Left Click" "Mouse1").replace "Right Click" "Mouse2"))
      | v => v
    else base name

/-- `Language.GetTextValue`, or a formatting mutant of it. -/
def textValue (mutant : Option String) (d : Dict) (e : Env) (key : String) : Except Boundary String := do
  if mutant != some "no-raw-fallback" && mutant != some "cond-invert" then return ← d.getTextValue e key
  let some raw := d.raw? key | return key
  let some vt ← VarText.create key raw | return raw
  if mutant == some "cond-invert" then
    return (← { vt with conditions := vt.conditions.map fun (n, r) => (n, !r) }.tryFormat e key).getD raw
  let args ← vt.variables.mapM fun n => do return (← resolve e key n).render
  appendFormat key vt.format args

def oldMan (mutant : Option String) (day remix : Bool) (life defense : Int) (seed : Nat) : Except Boundary Line := do
  if mutant == some "oldman-and" && !(day && !remix) then
    let (r, _) := (Lean4Terria.OriginalGreenSlime.Rng.seed seed).next 4
    return .legacy ((if life < 300 && defense < 10 then 85 else 89) + r)
  return (← oldManChat day remix life defense (Lean4Terria.OriginalGreenSlime.Rng.seed seed)).1

def main (args : List String) : IO UInt32 := do
  let (mutant, exePath, path) := match args with
    | ["--mutant", m, e, p] => (some m, e, p)
    | [e, p] => (none, e, p)
    | _ => (none, "", "")
  if path == "" then IO.eprintln "usage: ResidentText.lean [--mutant NAME] Terraria.exe text.txt"; return 2
  let exe ← IO.FS.readBinFile exePath
  let d ← match buildDict mutant exe with
    | .ok d => pure d
    | .error e => IO.eprintln s!"load: {e}"; return 1
  let lines ← IO.FS.lines path
  let mut keys : Array String := #[]
  let mut raws : Array (String × String) := #[]
  let mut envs : Array EnvCase := #[]
  let mut dialogs : Array (Nat × String) := #[]
  let mut chats : Array (List String) := #[]
  let mut jsons : Array String := #[]
  let mut jtexts : Array (String × String) := #[]
  let mut cur : Option EnvCase := none
  for l in lines do
    match l.splitOn " " with
    | ["key", k] => keys := keys.push (unhex k)
    | ["raw", k, v] => raws := raws.push (unhex k, unhex v)
    | ["env", n] => cur := some { name := n }
    | "world" :: pn :: wn :: rest =>
      if let some c := cur then
        let r := rest.toArray
        cur := some { c with
          world := { playerName := unhex pn, worldName := unhex wn, dayTime := bit r[0]!, bloodMoon := bit r[1]!,
                     eclipse := bit r[2]!, hardMode := bit r[3]!, raining := bit r[4]!, crimson := bit r[5]!,
                     downedMoonlord := bit r[6]!, downedGolemBoss := bit r[7]!, downedFishron := bit r[8]!,
                     downedFrost := bit r[9]!, downedMartians := bit r[10]!, downedHalloweenKing := bit r[11]!,
                     downedChristmasIceQueen := bit r[12]!, homeless := some (bit r[13]!),
                     zoneGraveyard := some (bit r[14]!), anglerQuestsFinished := some (nat r[15]!),
                     deathsPVE := some (nat r[16]!) }
          remix := bit r[17]! }
    | ["kb", ci, fav, dq, dl, rv, gp] =>
      if let some c := cur then
        cur := some { c with kb := { inventoryKey := unhex ci, favoriteKey := unhex fav, disableQuickTrash := bit dq,
                                     disableLeftShiftTrashCan := bit dl, reversedUpDownArmorSetBonuses := bit rv },
                             usingGamepad := bit gp }
    | ["npc", t, n] =>
      if let some c := cur then cur := some { c with world := { c.world with npcs := c.world.npcs.push (nat t, unhex n) } }
    | ["bind", t, ks] =>
      if let some c := cur then
        let ks := if ks == "-" then [] else (ks.splitOn ",").map unhex
        cur := some { c with binds := c.binds ++ [(t, ks)] }
    | ["tag", t, g, v] => if let some c := cur then cur := some { c with tags := c.tags.push (t, g, unhex v) }
    | ["text", k, v] => if let some c := cur then cur := some { c with texts := c.texts.push (unhex k, unhex v) }
    | ["end"] => if let some c := cur then envs := envs.push c; cur := none
    | ["dialog", n, v] => dialogs := dialogs.push (nat n, unhex v)
    | "chat" :: rest => chats := chats.push rest
    | ["json", x] => jsons := jsons.push (unhex x)
    | ["jtext", k, v] => jtexts := jtexts.push (unhex k, unhex v)
    | _ => pure ()
  let mut fails : Array String := #[]
  let note (fs : Array String) (m : String) : Array String := if fs.size < 12 then fs.push m else fs
  let mut allOk := true
  -- resources and keys
  IO.println s!"resources: {d.files.size} en-US files read in place from {exePath}"
  for (n, len) in d.files do IO.println s!"  {n} {len} bytes"
  IO.println s!"  names, order and lengths = vanilla 1.4.5.8 en-US: {d.isVanilla1458EnUS}"
  let orderOk := d.order == keys
  IO.println s!"keys: {d.order.size} Lean / {keys.size} vanilla, same insertion order: {orderOk}"
  if !orderOk || !d.isVanilla1458EnUS then allOk := false
  let mut rawOk := 0
  for (k, v) in raws do
    if d.raw? k == some v then rawOk := rawOk + 1
    else fails := note fails s!"raw {k}: lean {repr (d.raw? k)} vanilla {repr v}"
  IO.println s!"UnformattedValue (after the copy commands): {rawOk} / {raws.size} identical"
  if rawOk != raws.size then allOk := false
  -- texts, conditions and tags per environment
  for c in envs do
    if c.usingGamepad then IO.println s!"{c.name}: gamepad input, not replayed"; allOk := false; continue
    let e := makeEnv mutant d c
    let mut ok := 0
    let mut bnd := 0
    let mut condOk := 0
    let mut subst := 0
    let mut fallback := 0
    let mut uses : Std.HashMap String (Nat × Nat) := {}
    for (k, v) in c.texts do
      match textValue mutant d e k with
      | .ok got =>
        if got == v then ok := ok + 1 else fails := note fails s!"{c.name} {k}: lean {repr got} vanilla {repr v}"
      | .error b => bnd := bnd + 1; fails := note fails s!"{c.name} {k}: boundary {b}"
      -- GetValueIfConditionsMet: succeeds iff the text is plain or its formatted value differs from the raw text
      let raw := (d.raw? k).getD k
      let vt := match VarText.create k raw with | .ok r => r | _ => none
      let isVar := vt.isSome
      if let some vt := vt then
        subst := subst + 1
        if v == raw then fallback := fallback + 1
        for (n, _) in vt.conditions do uses := uses.insert ("?" ++ n) (let (a, b) := uses.getD ("?" ++ n) (0, 0); (a + 1, if v == raw then b + 1 else b))
        for n in vt.variables do uses := uses.insert n (let (a, b) := uses.getD n (0, 0); (a + 1, if v == raw then b + 1 else b))
      match d.textIfConditionsMet e k with
      | .ok r => if r.isSome == (!isVar || v != raw) then condOk := condOk + 1
                 else fails := note fails s!"{c.name} {k}: textIfConditionsMet {r.isSome}"
      | .error _ => pure ()
    IO.println s!"{c.name}: Language.GetTextValue {ok} / {c.texts.size} identical ({subst} with placeholders, {subst - fallback} formatted, {fallback} raw fallback; {bnd} boundaries); GetValueIfConditionsMet outcome {condOk} / {c.texts.size}"
    IO.println s!"  substitutions used (texts, of which raw fallback): {(uses.toList.mergeSort (fun a b => a.1 ≤ b.1)).map fun (n, a, b) => s!"{n} {a}/{b}"}"
    if ok != c.texts.size then allOk := false
    let kb := { c.kb with bindings := c.binds ++ c.kb.bindings.filter (fun (t, _) => !(c.binds.any (·.1 == t))) }
    let kb := if mutant == some "default-bindings" then c.kb else kb
    let mut tagOk := 0
    for (t, g, v) in c.tags do
      let got := (inputTag d kb t).map fun s =>
        if mutant == some "no-localize" then (s.replace "Left Click" "Mouse1").replace "Right Click" "Mouse2" else s
      if got == some v then tagOk := tagOk + 1 else fails := note fails s!"{c.name} tag {t} {g}: lean {repr got} vanilla {repr v}"
    IO.println s!"{c.name}: GenerateInputTag_ForCurrentGamemode {tagOk} / {c.tags.size} identical (60 triggers, gameplay and UI)"
    if tagOk != c.tags.size then allOk := false
  -- Lang.dialog
  let baseEnv := match envs[0]? with | some c => makeEnv mutant d c | none => fun _ => none
  let mut dOk := 0
  for (n, v) in dialogs do
    match d.dialog baseEnv n with
    | .ok got => if got == v then dOk := dOk + 1 else fails := note fails s!"dialog {n}: lean {repr got} vanilla {repr v}"
    | .error b => fails := note fails s!"dialog {n}: {b}"
  IO.println s!"Lang.dialog (Old Man 82-92, Guide 170-176, Help 177-223 / 331 / 401-404): {dOk} / {dialogs.size} identical"
  if dOk != dialogs.size then allOk := false
  -- GetChat as text
  let mut perState : Array (String × Nat × Nat) := #[]
  for ch in chats do
    match ch with
    | [npc, st, day, remix, life, de, blood, seed, v] =>
      let line : Except Boundary Line :=
        if npc == "oldman" then oldMan mutant (bit day) (bit remix) (nat life) (nat de) (nat seed)
        else match guideChat { dayTime := bit day, bloodMoon := bit blood } (Lean4Terria.OriginalGreenSlime.Rng.seed (nat seed)) with
          | .ok (l, _) => .ok l
          | .error e => .error (.unsupported e)
      let got := line >>= d.lineText baseEnv
      let good := match got with | .ok s => s == unhex v | .error _ => false
      if !good then fails := note fails s!"chat {npc} {st} {seed}: lean {repr got} vanilla {repr (unhex v)}"
      let tag := s!"{npc} {st}"
      perState := match perState.findIdx? (·.1 == tag) with
        | some i => perState.modify i fun (t, n, b) => (t, n + 1, if good then b else b + 1)
        | none => perState.push (tag, 1, if good then 0 else 1)
    | _ => pure ()
  for (t, n, b) in perState do
    IO.println s!"NPC.GetChat {t}: {n - b} / {n} texts identical"
    if b != 0 then allOk := false
  -- synthetic files through the vanilla loader (LoadLanguageFromFileTextJson(text, true)), added to the live dictionary
  let mut jd := d
  let mut refused := 0
  for doc in jsons do
    match Json.file "synthetic" doc.toUTF8 with
    | .error b => refused := refused + 1; IO.println s!"synthetic JSON refused: {b}"
    | .ok cats =>
      for (cat, kvs) in cats do
        for (k, v) in kvs do
          match jd.update "synthetic" (cat ++ "." ++ k) v with
          | .ok x => jd := x
          | .error b => IO.println s!"synthetic JSON: {b}"; allOk := false
  let rebEnv := match envs[3]? with | some c => makeEnv mutant d c | none => fun _ => none
  let mut jOk := 0
  let mut jRef := 0
  for (k, v) in jtexts do
    match jd.getTextValue rebEnv k with
    | .ok got =>
      if got == v then jOk := jOk + 1
      else if !jd.exists k then jRef := jRef + 1; IO.println s!"  refused by Lean, read by Newtonsoft: {k} = {repr v}"
      else fails := note fails s!"json {k}: lean {repr got} vanilla {repr v}"
    | .error b => fails := note fails s!"json {k}: {b}"
  IO.println s!"synthetic JSON (comments, trailing commas, repeated key, escapes, copy command left unexpanded): {jOk} / {jtexts.size - jRef} keys identical; {refused} Newtonsoft-only files refused as boundaries ({jRef} keys)"
  if jOk + jRef != jtexts.size || refused != 2 then allOk := false
  -- the Help probe and explicit boundaries
  if let (some c0, some c1) := (envs[0]?, envs[1]?) then
    match d.helpLangKey (makeEnv mutant d c0), d.helpLangKey (makeEnv mutant d c1) with
    | .ok h0, .ok h1 =>
      IO.println s!"Main.HelpText language probe GuideHelpText.Help_1063 / 1064 / 1065: no Bartender {[h0 1063, h0 1064, h0 1065]}, Bartender present {[h1 1063, h1 1064, h1 1065]}"
      if [h0 1063, h0 1064, h0 1065, h1 1063, h1 1064, h1 1065] != [false, true, true, true, true, true] then allOk := false
    | _, _ => allOk := false
    let unset : Env := env d { c1.world with homeless := none, zoneGraveyard := none, anglerQuestsFinished := none, deathsPVE := none } c1.kb
    let mut needs : Std.HashMap String Nat := {}
    for (k, _) in c1.texts do
      if let .error (.unknownSubstitution _ n) := d.getTextValue unset k then needs := needs.insert n (needs.getD n 0 + 1)
    IO.println s!"boundary check: the night texts with the optional world fields left unset -> unknownSubstitution {needs.toList.mergeSort (fun a b => a.1 ≤ b.1)}"
    IO.println s!"boundary check: strict text of a missing key -> {repr (d.text baseEnv "LegacyDialog.99999")}; GetTextValue -> {repr (d.getTextValue baseEnv "LegacyDialog.99999")}"
    IO.println s!"boundary check: input tag of an unknown trigger -> {repr (inputTag d {} "NoSuchTrigger")}; Line.none -> {repr (d.lineText baseEnv .none)}"
    IO.println s!"boundary check: '{"{"}Bogus{"}"}' (not a vanilla substitution: null) -> {repr (formatValue baseEnv "x" "a {Bogus} b")}; '{"{"}0:x{"}"}' -> {repr (formatValue baseEnv "x" "{0:x}{PlayerName}")}"
  for m in fails do IO.println s!"  first difference: {m}"
  IO.println s!"TOTAL {if allOk then "all identical" else "DIFFERENCES"}"
  return if allOk then 0 else 1
