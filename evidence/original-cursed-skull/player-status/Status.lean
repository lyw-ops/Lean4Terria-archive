import Lean4Terria.OriginalPlayerLiquidHealth

namespace Lean4Terria.OriginalPlayerCursed
open OriginalPlayerLiquidHealth

/-- Player.ResetEffects / UpdateBuffs transient flags, sampled before NPC contact. -/
structure Flags where
  noItems : Bool := false
  cursed : Bool := false
  deriving BEq, Repr, Inhabited

def flagsBeforeBuffs (health : Health) : Flags :=
  let active := (health.buffType.zip health.buffTime).any fun (id, time) => id == 23 && time > 0
  ⟨active, active⟩

/-- Native DelBuff excludes the final slot from compaction. -/
def delBuff (health : Health) (slot : Nat) : Health := Id.run do
  let mut types := health.buffType.set! slot 0
  let mut times := health.buffTime.set! slot 0
  let mut free := 0
  for index in [:types.size - 1] do
    if times[index]! != 0 && types[index]! != 0 then
      if free < index then
        types := (types.set! free types[index]!).set! index 0
        times := (times.set! free times[index]!).set! index 0
      free := free + 1
  return { health with buffType := types, buffTime := times }

/-- Scoped UpdateBuffs state for ordinary timers used by the dynamic fixtures. -/
def updateBuffs (health : Health) : Health × Flags :=
  ({ health with buffTime := (health.buffType.zip health.buffTime).map fun (id, time) =>
      if id > 0 && time > 0 then time - 1 else time }, flagsBeforeBuffs health)

def expire (health : Health) : Health := Id.run do
  let mut health := health
  for index in [:health.buffType.size] do
    if health.buffType[index]! > 0 && health.buffTime[index]! ≤ 0 then
      health := delBuff health index
  return health

def removeImmuneCurse (health : Health) (immune : Bool) : Health := Id.run do
  let mut health := health
  if immune then
    for index in [:health.buffType.size] do
      if health.buffType[index]! == 23 && health.buffTime[index]! > 0 then
        health := delBuff health index
  return health

private def debuffs : Array Nat :=
  #[20,21,22,23,24,25,28,30,31,32,33,34,35,36,37,38,39,43,44,46,47,67,68,69,70,72,80,
    86,87,88,89,94,103,119,120,137,144,145,146,147,148,149,153,156,157,158,160,163,164,
    169,183,186,189,194,195,196,197,199,203,204,215,320,321,323,324,332,333,334,344,350,
    353,395,397,398,399,400]

def addCurse (health : Health) (immune : Bool) : Health :=
  if immune then health
  else if health.buffType.contains 23 || health.buffType.contains 0 then health.addBuff 23 240
  else match health.buffType.findIdx? (fun type => !debuffs.contains type) with
    | some index => (delBuff health index).addBuff 23 240
    | none => health

/-- A start gate is separate from physical input so release latches keep their real value. -/
def weaponInput (animation : Nat) (held noItems : Bool) : Bool :=
  held && (!noItems || animation > 0)

/-- Tool timing renews at animation 1, so that renewal also needs the start gate. -/
def toolInput (animation : Nat) (held noItems : Bool) : Bool :=
  held && (!noItems || animation > 1)

end Lean4Terria.OriginalPlayerCursed
