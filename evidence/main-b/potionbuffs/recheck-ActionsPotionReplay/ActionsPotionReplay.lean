import Lean.Data.Json
import Lean4Terria.OriginalHealingPotions
import Lean4Terria.OriginalPlayerActions
open Lean Lean4Terria OriginalCombatText OriginalHealingPotions
open OriginalForestChatLayout (Font Color Rect)

/-! Independent replay: every scenario starts from the declared native snapshot, then Lean carries its own player,
inventory, buffs, mana-heat fields, RNG and the shared 100-slot text pool through the declared operations. The
native snapshots and the ordered effect requests are only asserted, never fed back. -/

private def a (j : Json) := j.getArr?.toOption.getD #[]
private def n (j : Json) := j.getNat?.toOption.getD 0
private def i (j : Json) := j.getInt?.toOption.getD 0
private def b (j : Json) := j.getBool?.toOption.getD false
private def s (j : Json) := j.getStr?.toOption.getD ""
private def f := Json.getObjValD
private def num (j : Json) := Float32.ofBits (n j).toUInt32
private def vec2 (j : Json) : Vec2 := ⟨num (a j)[0]!,num (a j)[1]!⟩
private def color (j : Json) : Color :=
  let v := (n j).toUInt32
  ⟨(v &&& 255).toNat,((v >>> 8) &&& 255).toNat,((v >>> 16) &&& 255).toNat,(v >>> 24).toNat⟩
private def check [BEq α] [Repr α] (label : String) (x y : α) : IO Unit := do
  unless x == y do throw (IO.userError s!"{label}: Lean {repr x}, original {repr y}")
private def rngCheck (tag : String) (rng : UnifiedRandom) (j : Json) : IO Unit := do
  check (tag++" RNG index") rng.state.2 (n (f j "index"))
  check (tag++" full RNG") (rng.state.1.map Int32.toInt) ((a (f j "table")).map i)
private def entryOf (j : Json) : Entry := {
  active:=b (f j "active"),text:=s (f j "text"),position:=vec2 (f j "position"),velocity:=vec2 (f j "velocity")
  alpha:=num (f j "alpha"),alphaDir:=i (f j "alphaDir"),scale:=num (f j "scale"),rotation:=num (f j "rotation")
  color:=color (f j "color"),lifeTime:=i (f j "lifeTime"),crit:=b (f j "crit"),dot:=b (f j "dot") }
private def entryCheck (tag : String) (e : Entry) (x : Entry) : IO Unit := do
  check (tag++" active/text") (e.active,e.text) (x.active,x.text)
  check (tag++" position") (e.position.x.toBits,e.position.y.toBits) (x.position.x.toBits,x.position.y.toBits)
  check (tag++" velocity") (e.velocity.x.toBits,e.velocity.y.toBits) (x.velocity.x.toBits,x.velocity.y.toBits)
  check (tag++" alpha/dir") (e.alpha.toBits,e.alphaDir) (x.alpha.toBits,x.alphaDir)
  check (tag++" scale/rotation") (e.scale.toBits,e.rotation.toBits) (x.scale.toBits,x.rotation.toBits)
  check (tag++" color/lifetime") (e.color.packed,e.lifeTime) (x.color.packed,x.lifeTime)
  check (tag++" crit/dot") (e.crit,e.dot) (x.crit,x.dot)
private def slotsOf (j : Json) : Array Slot := (a j).map fun e => ⟨n (a e)[0]!,i (a e)[1]!⟩
private def vector (j : Json) : OriginalCollision.Vector := ⟨num (a j)[0]!,num (a j)[1]!⟩

private def playerOf (snap : Json) : Player :=
  let p := f snap "player"
  let health : OriginalPlayerLiquidHealth.Health := {
    statLife:=i (f p "statLife"),statLifeMax:=i (f p "statLifeMax"),statLifeMax2:=i (f p "statLifeMax2")
    statMana:=i (f p "statMana"),statManaMax:=i (f p "statManaMax"),breath:=i (f p "breath")
    immune:=b (f p "immune"),immuneTime:=i (f p "immuneTime"),immuneNoBlink:=b (f p "immuneNoBlink")
    hurtCooldowns:=(a (f p "hurtCooldowns")).map i,buffType:=(a (f p "buffType")).map n,buffTime:=(a (f p "buffTime")).map i
    noItems:=b (f p "noItems"),cursed:=b (f p "cursed"),dead:=b (f p "dead") }
  { health,statManaMax2:=i (f p "statManaMax2"),potionDelay:=i (f p "potionDelay"),manaPotionDelay:=i (f p "manaPotionDelay")
    potionDelayTime:=i (f p "potionDelayTime"),restorationDelayTime:=i (f p "restorationDelayTime")
    mushroomDelayTime:=i (f p "mushroomDelayTime"),eggnogDelayTime:=i (f p "eggnogDelayTime")
    pStone:=b (f p "pStone"),frozen:=b (f p "frozen"),webbed:=b (f p "webbed"),stoned:=b (f p "stoned"),manaSick:=b (f p "manaSick")
    pending:=b (f snap "pending"),inventory:=slotsOf (f snap "inventory"),bank4:=slotsOf (f snap "bank")
    manaHeat:={heat:=0,latestBonus:=num (f p "latestBonus"),latestDuration:=num (f p "latestDuration")}
    position:=vector (f p "position"),width:=n (f p "width"),height:=n (f p "height") }

private def playerCheck (tag : String) (p : Player) (snap : Json) (full : Bool) : IO Unit := do
  let j := f snap "player"
  let h := p.health
  check (tag++" life/mana stats") #[h.statLife,h.statLifeMax,h.statLifeMax2,h.statMana,h.statManaMax,p.statManaMax2,h.breath]
    (#["statLife","statLifeMax","statLifeMax2","statMana","statManaMax","statManaMax2","breath"].map fun k => i (f j k))
  check (tag++" delays") #[p.potionDelay,p.manaPotionDelay,p.potionDelayTime,p.restorationDelayTime,p.mushroomDelayTime,p.eggnogDelayTime,h.immuneTime]
    (#["potionDelay","manaPotionDelay","potionDelayTime","restorationDelayTime","mushroomDelayTime","eggnogDelayTime","immuneTime"].map fun k => i (f j k))
  check (tag++" flags") #[p.pStone,h.immune,h.immuneNoBlink,h.noItems,h.cursed,h.dead,p.frozen,p.webbed,p.stoned,p.manaSick]
    (#["pStone","immune","immuneNoBlink","noItems","cursed","dead","frozen","webbed","stoned","manaSick"].map fun k => b (f j k))
  check (tag++" hurt cooldowns") h.hurtCooldowns ((a (f j "hurtCooldowns")).map i)
  check (tag++" buff types") h.buffType ((a (f j "buffType")).map n)
  check (tag++" buff times") h.buffTime ((a (f j "buffTime")).map i)
  check (tag++" mana heat fields") (p.manaHeat.latestBonus.toBits,p.manaHeat.latestDuration.toBits) ((num (f j "latestBonus")).toBits,(num (f j "latestDuration")).toBits)
  check (tag++" body") (p.position.x.toBits,p.position.y.toBits,p.width,p.height) ((vector (f j "position")).x.toBits,(vector (f j "position")).y.toBits,n (f j "width"),n (f j "height"))
  if full then
    check (tag++" inventory") p.inventory (slotsOf (f snap "inventory"))
    check (tag++" void bag") p.bank4 (slotsOf (f snap "bank"))
    check (tag++" pending") p.pending (b (f snap "pending"))

/-- Canonical request strings, Lean side and native side. -/
private def leanEffect : Effect → String
  | .sound id st pos vol pitch => s!"sound|{id}|{st}|{pos.x.toBits}|{pos.y.toBits}|{vol.toBits}|{pitch.toBits}"
  | .addBuff t time quiet => s!"buff|{t}|{time}|{quiet}"
  | .text r c amount dramatic dot => s!"text|{r.x},{r.y},{r.w},{r.h}|{c.packed}|{amount}|{dramatic}|{dot}"
  | .achievement e => s!"achievement|{e}"
private def nativeEvent (e : Json) : String :=
  match s (f e "kind") with
  | "sound" =>
    let st := f e "style"
    s!"sound|{n (f st "SoundId")}|{n (f st "_style")}|{n (a (f e "position"))[0]!}|{n (a (f e "position"))[1]!}|{n (f e "volume")}|{n (f e "pitch")}"
  | "buff" => s!"buff|{n (f e "type")}|{i (f e "time")}|{b (f e "quiet")}"
  | "text" =>
    let r := a (f e "rect")
    s!"text|{i r[0]!},{i r[1]!},{i r[2]!},{i r[3]!}|{n (f e "color")}|{i (f e "amount")}|{b (f e "dramatic")}|{b (f e "dot")}"
  | _ => s!"achievement|{n (f e "id")}"

structure Run where
  player : Player
  rng : OriginalPlayerLiquidHealth.Rng
  pool : Array Entry

private def refJson : Option SlotRef → Json
  | none => Json.null
  | some (.inventory k) => Json.mkObj [("where","inventory"),("index",k)]
  | some (.bank k) => Json.mkObj [("where","bank"),("index",k)]
private def refOf (j : Json) : Option SlotRef :=
  if j == Json.null then none
  else if s (f j "where") == "inventory" then some (.inventory (n (f j "index")))
  else if s (f j "where") == "bank" then some (.bank (n (f j "index")))
  else none

private def withRect (run : Run) : Run :=
  { run with rng := { run.rng with text := run.rng.text.map fun c => { c with rect := ⟨run.player.position.x.toInt32.toInt,run.player.position.y.toInt32.toInt,run.player.width,run.player.height⟩ } } }

private def applyOp (op : Json) (run : Run) : Run × Option (Option SlotRef) × Array Effect :=
  let p := run.player
  let name := s (f op "op")
  let upd (o : Outcome) : Run × Option (Option SlotRef) × Array Effect :=
    ({ run with player := o.player, rng := o.rng }, none, o.effects)
  -- main B: the presses go through Player.Update's key gates (OriginalPlayerActions.quickKeys), a fresh press
  -- (control && release) of exactly one key; the gate must report the key latched (release := false).
  let viaKeys (heal : Bool) : Run × Option (Option SlotRef) × Array Effect :=
    let r := Lean4Terria.OriginalPlayerActions.quickKeys p run.rng
      { controlQuickHeal := heal, releaseQuickHeal := true, controlQuickMana := !heal, releaseQuickMana := true }
    let latched := if heal then (r.keys.releaseQuickHeal, r.keys.releaseQuickMana) == (false, true)
      else (r.keys.releaseQuickHeal, r.keys.releaseQuickMana) == (true, false)
    if latched then ({ run with player := r.player, rng := r.rng }, none, r.effects)
    else (run, some none, #[])  -- latch failure: no press applied, the next state comparison fails
  if name == "heal" then viaKeys true
  else if name == "mana" then viaKeys false
  else if name == "getHeal" then (run, some p.quickHealItem, #[])
  else if name == "getMana" then (run, some p.quickManaItem, #[])
  else if name == "delay" then upd (applyPotionDelay p (n (f op "type")) run.rng)
  else if name == "life" then upd (applyLifeAndOrMana p (n (f op "type")) run.rng)
  else if name == "heat" then
    let (p', e) := applyManaPotionManaHeat p (n (f op "type"))
    ({ run with player := p' }, none, e)
  else if name == "tick" then ({ run with player := p.tick }, none, #[])
  else if name == "set" then
    let field := s (f op "field")
    let v := f op "value"
    let p' :=
      if field == "statLife" then { p with health := { p.health with statLife := i v } }
      else if field == "breath" then { p with health := { p.health with breath := i v } }
      else if field == "pending" then { p with pending := b v }
      else if field == "manaPotionDelay" then { p with manaPotionDelay := i v }
      else p
    ({ run with player := p' }, none, #[])
  else (run, none, #[])

private def runScenario (fonts : Fonts) (sc : Json) : IO (Nat × Nat × Nat) := do
  let name := s (f sc "name")
  let spec := f sc "spec"
  let initial := f sc "initial"
  let missing := b (f spec "missingFont")
  let player := playerOf initial
  let gravity := num (f (f initial "player") "gravDir")
  let mut nativePool : Array Entry := Array.replicate 100 {}
  for d in a (f initial "pool") do nativePool := nativePool.set! (n (f d "slot")) (entryOf (f d "entry"))
  let measure : Measure := if missing then fun _ _ => .error "declared real font asset absent" else fonts.measure
  let channel : OriginalCombatTextChannel.Channel := {
    state := ⟨Vector.ofFn fun k => nativePool[k.val]!⟩, context := {netMode:=0,noPooling:=false,gravity},
    rect := ⟨0,0,player.width,player.height⟩, measure }
  let rng : OriginalPlayerLiquidHealth.Rng := {stream := UnifiedRandom.seed (i (f spec "seed")), text := some channel}
  let mut run : Run := { player, rng, pool := nativePool }
  playerCheck (name++" initial") run.player initial true
  rngCheck (name++" initial") run.rng.stream (f initial "random")
  let some text := run.rng.text | throw (IO.userError "channel lost")
  for k in [:100] do entryCheck s!"{name} initial slot{k}" (text.state.slots.getD k {}) nativePool[k]!
  let ops := a (f sc "ops")
  let steps := a (f sc "steps")
  let mut presses := 0
  let mut effectsSeen := 0
  let mut ticks := 0
  for k in [:steps.size] do
    let op := ops[k]!
    let st := steps[k]!
    let tag := s!"{name} step{k} {s (f op "op")}"
    run := withRect run
    let (run', result, effects) := applyOp op run
    run := run'
    let nativeError := f st "error" != Json.null
    check (tag++" explicit error boundary") run.rng.boundary.isSome nativeError
    if nativeError then run := { run with rng := { run.rng with boundary := none } }
    check (tag++" ordered requests") (effects.map leanEffect) ((a (f st "events")).map nativeEvent)
    effectsSeen := effectsSeen + effects.size
    if let some chosen := result then
      check (tag++" chosen slot") (refJson chosen).compress (f st "result").compress
    let snap := f st "snapshot"
    if snap != Json.null then
      if s (f op "op") == "tick" then
        playerCheck tag run.player (Json.mkObj [("player",f snap "player")]) false
        rngCheck tag run.rng.stream (f snap "random")
        check (tag++" sample count") run.rng.draws (n (f snap "samples"))
        ticks := ticks + 1
      else
        for d in a (f snap "pool") do nativePool := nativePool.set! (n (f d "slot")) (entryOf (f d "entry"))
        playerCheck tag run.player snap true
        rngCheck tag run.rng.stream (f snap "random")
        check (tag++" sample count") run.rng.draws (n (f snap "samples"))
        let some text := run.rng.text | throw (IO.userError (tag++" text channel lost"))
        for q in [:100] do entryCheck s!"{tag} text slot{q}" (text.state.slots.getD q {}) nativePool[q]!
        presses := presses + 1
  return (presses, effectsSeen, ticks)

def main (args : List String) : IO Unit := do
  let [path] := args | throw (IO.userError "expected native JSON")
  let data ← IO.ofExcept (Json.parse (← IO.FS.readFile path))
  let fonts : Fonts := ⟨Font.parse "Fonts/Combat_Text" (← IO.FS.readFile ".lake/original-healing-potions/Combat_Text.font"),
    Font.parse "Fonts/Combat_Crit" (← IO.FS.readFile ".lake/original-healing-potions/Combat_Crit.font")⟩
  -- the item table and Main.debuff set that the Lean module embeds
  let table := f data "table"
  let rows := a (f table "items")
  for r in rows do
    let t := n (f r "type")
    let info := itemInfo t
    let sound := f r "useSound"
    check s!"item {t} table" (info.healLife,info.healMana,info.potion,info.buffType,info.buffTime,info.soundStyle)
      (i (f r "healLife"),i (f r "healMana"),b (f r "potion"),n (f r "buffType"),i (f r "buffTime"),n (f sound "_style"))
    check s!"item {t} SoundId" 2 (n (f sound "SoundId"))
  check "item table size" ((List.range 6200).filter fun t => (itemInfo t) != {}).length rows.size
  check "Main.debuff set" ((List.range 500).filter isDebuff) ((a (f table "debuff")).toList.map n)
  check "static delays" (potionDelayBase,restorationDelayBase,mushroomDelayBase,manaSickTime,philosopherMultiplier.toBits)
    (i (f table "potionDelay"),i (f table "restorationDelay"),i (f table "mushroomDelay"),i (f table "manaSickTime"),(n (f table "philosopher")).toUInt32)
  check "maxBuffs" maxBuffs (n (f table "maxBuffs"))
  check "AddBuffTimeAdditivelyToCap" (((List.range 700).filter (fun t => additiveCap t != 0)).map fun t => (t,additiveCap t))
    ((a (f table "additiveCaps")).toList.map fun e => (n (a e)[0]!,i (a e)[1]!))
  -- the AddBuff exclusions that are NOT modelled must not apply to the buff types potions request
  for t in [21,48,94,396] do
    check s!"buff {t} is not a fed state / pet / melee buff" ((a (f table "fedStates")).toList.map n ++ (a (f table "pets")).toList.map n ++ (a (f table "melee")).toList.map n |>.contains t) false
  IO.println s!"PASS item table ({rows.size} items), Main.debuff ({(a (f table "debuff")).size} types) and static delays"
  let mut count := 0
  let mut presses := 0
  let mut effects := 0
  let mut ticks := 0
  for sc in a (f data "scenarios") do
    let (p,e,t) ← runScenario fonts sc
    presses := presses+p
    effects := effects+e
    ticks := ticks+t
    count := count+1
  IO.println s!"PASS {count} scenarios: {presses} full state comparisons, {effects} ordered effect requests, {ticks} checked tick snapshots"
