import Lean4Terria.OriginalForestGuideDialogue
import Std.Data.HashMap

/-!
Replay of the vanilla 1.4.5.8 Guide interaction capture `../cases/guide.txt` (written by `probe/guide_tolean.py`).

* `hover`: every probe starts from `talkNPC = -1`, `npcChatText = ""`, `npcChatRelease = true`, a right click and
  `Main.rand = new UnifiedRandom(SEED)`; `OriginalForestGuideDialogue.hover` runs on the captured NPC slots, player
  position and mouse point and is compared with `talkNPC`, the text's key, `npcChatRelease`, `HoveringOverAnNPC`,
  `currentNPCShowingChatBubble`, `player.noThrow` (after `dropItemCheck`'s head, inventory closed) and the whole
  `Main.rand` table after the call. Bubble and `noThrow` are only written by a hover, so they are carried between probes.
* `help`: per context, `Main.helpText = 0`, then `helpButton` pressed repeatedly on the Lean state (chained), compared
  with `Main.helpText` and the text's key after every press.
* `close`: a talk started by `hover` (seed 777, in the world the last Help context left: hard mode, so `GetChat` rolls
  the chatter `Next(8)` before `Next(3)`; compared with `closestart` incl. the stream table), then `updateClose` once per update with the
  player moved one pixel left each time (chained), compared with `talkNPC` and the text.
* `closebtn`: a talk started (seed 778, same world, compared with `closebtnstart`), then `closeButton`.

usage: lean --run GuideDialogue.lean [--mutant NAME] guide.txt
  mutants (negative controls; each must make the replay fail):
    frame-w     Guide draw frame width 38 instead of 40
    chat-draw   one extra Main.rand draw before GetChat
    chat-phase  Main.rand seeded with SEED + 1 (another stream)
    help-bartender  Help: the Bartender key 1063 never offered
    no-drop     noThrow left at 4 (no dropItemCheck when the chat opens)
  (`replay.sh --mutant` adds mutated copies of the module: reach edge, help wrap, rule order.)
-/

open Lean4Terria
open Lean4Terria.OriginalForestGuideDialogue

def int (s : String) : Int := s.toInt?.getD 0
def nat (s : String) : Nat := s.toNat?.getD 0
def f32 (s : String) : Float32 := Float32.ofBits (nat s).toUInt32
def bb (b : Bool) : String := if b then "1" else "0"
def idt (b : Bool) : String := if b then "identical" else "DIFFERENT"

structure Hctx where
  player : HelpPlayer
  world : HelpWorld

def parseHctx (fields : List String) (projHook : Nat → Bool) : Hctx := Id.run do
  let mut inv : Array Item := Array.replicate 58 {}
  let mut p : HelpPlayer := { inventory := #[] }
  let mut w : HelpWorld := { projHook }
  let mut rest := fields
  while true do
    match rest with
    | k :: v :: tail =>
      rest := tail
      let b := v == "1"
      if k.startsWith "inv" then
        let i := nat (k.drop 3).toString
        match (v.splitOn ",").map int with
        | [t, pk, ax, hm, sh] => inv := inv.set! i { type := t, pick := pk, axe := ax, hammer := hm, shoot := sh }
        | _ => pure ()
      else match k with
        | "misc4" => p := { p with hookEquipped := int v != 0 }
        | "statLifeMax" => p := { p with statLifeMax := int v }
        | "statManaMax" => p := { p with statManaMax := int v }
        | "statDefense" => p := { p with statDefense := int v }
        | "difficulty" => p := { p with difficulty := nat v }
        | "anglerQuestsFinished" => p := { p with anglerQuestsFinished := int v }
        | "wingsLogic" => p := { p with wingsLogic := int v }
        | "mountActive" => p := { p with mountActive := b }
        | "Main.hardMode" => w := { w with hardMode := b }
        | "WorldGen.crimson" => w := { w with crimson := b }
        | "WorldGen.shadowOrbSmashed" => w := { w with shadowOrbSmashed := b }
        | "NPC.downedBoss1" => w := { w with downedBoss1 := b }
        | "NPC.downedBoss2" => w := { w with downedBoss2 := b }
        | "NPC.downedBoss3" => w := { w with downedBoss3 := b }
        | "NPC.downedQueenBee" => w := { w with downedQueenBee := b }
        | "NPC.downedMechBoss1" => w := { w with downedMechBoss1 := b }
        | "NPC.downedMechBoss2" => w := { w with downedMechBoss2 := b }
        | "NPC.downedMechBoss3" => w := { w with downedMechBoss3 := b }
        | "NPC.downedMechBossAny" => w := { w with downedMechBossAny := b }
        | "NPC.downedPlantBoss" => w := { w with downedPlantBoss := b }
        | "NPC.downedGolemBoss" => w := { w with downedGolemBoss := b }
        | "NPC.downedGoblins" => w := { w with downedGoblins := b }
        | "NPC.downedPirates" => w := { w with downedPirates := b }
        | "NPC.downedMartians" => w := { w with downedMartians := b }
        | "NPC.downedFishron" => w := { w with downedFishron := b }
        | "NPC.downedHalloweenTree" => w := { w with downedHalloweenTree := b }
        | "NPC.downedHalloweenKing" => w := { w with downedHalloweenKing := b }
        | "NPC.downedChristmasIceQueen" => w := { w with downedChristmasIceQueen := b }
        | "NPC.downedChristmasTree" => w := { w with downedChristmasTree := b }
        | "NPC.downedChristmasSantank" => w := { w with downedChristmasSantank := b }
        | "NPC.downedMoonlord" => w := { w with downedMoonlord := b }
        | "NPC.LunarApocalypseIsUp" => w := { w with lunarApocalypseIsUp := b }
        | "NPC.downedDeerclops" => w := { w with downedDeerclops := b }
        | "adamantite" => w := { w with adamantiteTier := int v }
        | "npcs" =>
          let ns := (v.splitOn ";").filterMap fun e => match (e.splitOn ",") with
            | [t, town] => some (nat t, town == "1")
            | _ => none
          w := { w with npcs := ns.toArray }
        | _ => panic! s!"unknown hctx field {k}"
    | _ => break
  return ⟨{ p with inventory := inv }, w⟩

def main (args : List String) : IO UInt32 := do
  let (mutant, path) := match args with
    | ["--mutant", m, p] => (some m, p)
    | [p] => (none, p)
    | _ => (none, "")
  if path == "" then
    IO.eprintln "usage: GuideDialogue.lean [--mutant NAME] guide.txt"; return 2
  let lines := (← IO.FS.lines path).toList.map (fun l => (l.splitOn " ").filter (· != ""))
  -- fixture
  let mut tileRange : Int × Int := (5, 3)
  let mut npcs : Array Npc := #[]
  let mut pw : Int := 20
  let mut ph : Int := 42
  let mut projHook : Array Nat := #[]
  for l in lines do
    match l with
    | ["reach", x, y] => tileRange := (int x, int y)
    | ["npc", i, a, t, town, x, y, w, h, fw, fh] =>
      let fw := if mutant == some "frame-w" && nat t == 22 then int fw - 2 else int fw
      npcs := npcs.push { index := nat i, active := a == "1", type := nat t, townNPC := town == "1",
                          body := ⟨f32 x, f32 y, int w, int h⟩, frameWidth := fw, frameHeight := int fh }
    | ["player", w, h] => pw := int w; ph := int h
    | "projhook" :: ts => projHook := (ts.map nat).toArray
    | _ => pure ()
  let hookFn := fun (t : Nat) => projHook.contains t
  let playerAt (x y : Float32) : Player := { body := ⟨x, y, pw, ph⟩ }
  let doHover (px py : Float32) (mx my : Int) (seedV : Int) (chat : ChatWorld := {}) : Result := Id.run do
    let mut rng := OriginalGreenSlime.Rng.seed (if mutant == some "chat-phase" then seedV + 1 else seedV)
    if mutant == some "chat-draw" then rng := (rng.next 2).2
    let input : Input := { mouse := ⟨mx, my, 1, 1⟩, mouseRight := true, tileRangeX := tileRange.1, tileRangeY := tileRange.2 }
    hover input (playerAt px py) npcs chat rng {}
  let noThrowAfter (r : Result) (prev : Int) : Int :=
    match r.effects.noThrow with
    | none => prev
    | some t => if r.effects.closeWindows && mutant != some "no-drop" then dropItemCheckNoThrow false t else t
  let mut total := 0
  let mut bad := 0
  let mut firstBad : Array String := #[]
  let mut counts : Std.HashMap String (Nat × Nat) := {}
  let mut bubble : Int := -1
  let mut noThrow : Int := 0
  let mut started := 0
  let mut draws : Std.HashMap Nat Nat := {}
  -- hover probes
  for l in lines do
    match l with
    | "hover" :: tag :: px :: py :: mx :: my :: sd :: talk :: key :: rel :: hov :: bub :: nt :: table =>
      let r := doHover (f32 px) (f32 py) (int mx) (int my) (int sd)
      if let some u := r.unsupported then
        IO.eprintln s!"hover {tag}: unsupported {u}"; return 1
      bubble := match r.effects.hovering with | some i => i | none => bubble
      noThrow := noThrowAfter r noThrow
      if r.state.talkNPC == 1 then started := started + 1
      -- how many draws the call made: compare with the seeded generator stepped k times
      let mut g := OriginalGreenSlime.Rng.seed (int sd)
      for k in [0:4] do
        if g.table == r.rng.table then draws := draws.insert k (draws.getD k 0 + 1); break
        g := (g.internalSample).2
      let got := [toString r.state.talkNPC, r.state.text.toKey, bb r.state.npcChatRelease, bb r.effects.hovering.isSome,
                  toString bubble, toString noThrow] ++ r.rng.table.toList.map (toString ·.toInt)
      let want := [talk, key, rel, hov, bub, nt] ++ table
      let kind := String.ofList (tag.toList.takeWhile Char.isAlpha)
      total := total + 1
      let (n, b) := counts.getD kind (0, 0)
      if got != want then
        bad := bad + 1
        counts := counts.insert kind (n + 1, b + 1)
        if firstBad.size < 5 then
          firstBad := firstBad.push s!"hover {tag}: lean {got.take 6} original {want.take 6} table {got.drop 6 == want.drop 6}"
      else counts := counts.insert kind (n + 1, b)
    | _ => pure ()
  for (k, (n, b)) in counts.toList.mergeSort (fun a b => a.1 ≤ b.1) do
    IO.println s!"hover {k}: {n - b} / {n} identical"
  IO.println s!"hover probes that opened the chat: {started}; Main.rand draws per call: {(draws.toList.mergeSort (fun a b => a.1 ≤ b.1))}"
  -- help
  let mut ctxs : Std.HashMap Nat Hctx := {}
  let mut helpState : Std.HashMap Nat State := {}
  let mut helpCounts : Std.HashMap Nat (Nat × Nat) := {}
  for l in lines do
    match l with
    | "hctx" :: ci :: fields =>
      let c := parseHctx fields hookFn
      ctxs := ctxs.insert (nat ci) c
      helpState := helpState.insert (nat ci) {}
    | ["help", ci, k, h, key] =>
      let c : Hctx := ctxs.getD (nat ci) ⟨{ inventory := #[] }, {}⟩
      let langKey := if mutant == some "help-bartender" then (fun h => h != 1063 && enUSHelpKey c.world h) else enUSHelpKey c.world
      let st := helpState.getD (nat ci) {}
      match helpButton c.player c.world langKey st with
      | .error e => IO.eprintln s!"help {ci} {k}: {e}"; return 1
      | .ok (st', _) =>
        helpState := helpState.insert (nat ci) st'
        total := total + 1
        let (n, b) := helpCounts.getD (nat ci) (0, 0)
        if st'.helpText != int h || st'.text.toKey != key then
          bad := bad + 1
          helpCounts := helpCounts.insert (nat ci) (n + 1, b + 1)
          if firstBad.size < 5 then firstBad := firstBad.push s!"help {ci} press {k}: lean {st'.helpText} {st'.text.toKey} original {h} {key}"
        else helpCounts := helpCounts.insert (nat ci) (n + 1, b)
    | _ => pure ()
  let names := #["fresh", "early", "hardmode", "evil", "mech", "late"]
  for (ci, (n, b)) in helpCounts.toList.mergeSort (fun a b => a.1 ≤ b.1) do
    IO.println s!"help context {ci} ({names.getD ci "?"}): {n - b} / {n} presses identical"
  -- close when out of range
  let chat0 := lines.find? (fun l => l.take 2 == ["hover", "chat0"])
  let closes := lines.filter (fun l => l.head? == some "close")
  match chat0, closes with
  | some (_ :: _ :: px :: py :: mx :: my :: _), (_ :: _ :: _ :: _ :: _) =>
    -- these talks come after the Help contexts, whose world (hard mode, spawned NPCs) stays: GetChat sees the last one
    let last := (ctxs.toList.mergeSort (fun a b => a.1 ≥ b.1)).head?.map (·.2.world)
    let chat : ChatWorld := { hardMode := last.any (·.hardMode), taxCollector := last.any (·.npcs.any (·.1 == 441)) }
    let startOk (name : String) (r : Result) : Bool := match lines.find? (fun l => l.head? == some name) with
      | some (_ :: talk :: key :: table) => toString r.state.talkNPC == talk && r.state.text.toKey == key &&
          r.rng.table.toList.map (toString ·.toInt) == table
      | _ => false
    let r := doHover (f32 px) (f32 py) (int mx) (int my) 777 chat
    let mut st := r.state
    total := total + 1
    let ok1 : Bool := startOk "closestart" r
    if !ok1 then bad := bad + 1; firstBad := firstBad.push s!"closestart: lean {st.talkNPC} {st.text.toKey}"
    IO.println s!"talk before the close updates (hard-mode world, seed 777): {idt ok1} ({st.text.toKey})"
    let mut okN := 0
    let mut closedAt : Option Nat := none
    for l in closes do
      match l with
      | [_, k, x, _, talk, key] =>
        let (st', eff) := updateClose tileRange.1 tileRange.2 (playerAt (f32 x) (f32 py)) npcs st
        if st'.talkNPC == -1 && st.talkNPC != -1 then
          closedAt := some (nat k)
          if eff.sound != some 11 then bad := bad + 1; firstBad := firstBad.push s!"close {k}: sound {eff.sound}"
        st := st'
        total := total + 1
        if toString st.talkNPC == talk && st.text.toKey == key then okN := okN + 1
        else
          bad := bad + 1
          if firstBad.size < 5 then firstBad := firstBad.push s!"close {k}: lean {st.talkNPC} {st.text.toKey} original {talk} {key}"
      | _ => pure ()
    IO.println s!"close (Player.Update, player 1 px further left per update): {okN} / {closes.length} identical; closed at update {closedAt}"
    -- Close button
    let r := doHover (f32 px) (f32 py) (int mx) (int my) 778 chat
    total := total + 1
    let ok2 : Bool := startOk "closebtnstart" r
    if !ok2 then bad := bad + 1; firstBad := firstBad.push s!"closebtnstart: lean {r.state.text.toKey}"
    IO.println s!"talk before the Close button (seed 778): {idt ok2} ({r.state.text.toKey})"
    let (stB, eff) := closeButton r.state
    total := total + 1
    match lines.find? (fun l => l.head? == some "closebtn") with
    | some [_, talk, key, corner] =>
      let ok := toString stB.talkNPC == talk && stB.text.toKey == key && toString stB.cornerItem == corner && eff.sound == some 11
      IO.println s!"close button: {idt ok}"
      if !ok then bad := bad + 1
    | _ => bad := bad + 1
  | _, _ => IO.eprintln "no close data"; return 1
  for m in firstBad do IO.println s!"  first difference: {m}"
  IO.println s!"TOTAL {total - bad} / {total} identical"
  return if bad == 0 then 0 else 1
