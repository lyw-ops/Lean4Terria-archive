import VoidOverflow.Basic
import VoidOverflow.Tables

/-! Binding of `Traits` to the vanilla tables. Inside the repo, pass
`OriginalItemStats.maxStack`, `OriginalItemStats.hasUseStyle` and
`OriginalItemStats.onlyNeedOneInInventory`; `OriginalItemStats.fitsAmmoSlot` and
`autoFillAmmoSlot` equal `Tables.fitsAmmoSlot` / `Tables.fillsEmptyAmmoSlot`
(`native/work/tables-crosscheck.txt`), so either may be used. -/

namespace Lean4Terria.VoidOverflowDraft

def Traits.vanilla (maxStack : UInt16 → Nat) (hasUseStyle onlyNeedOne : UInt16 → Bool) : Traits :=
  { maxStack, hasUseStyle, onlyNeedOne
    fitsAmmoSlot := Tables.fitsAmmoSlot
    canFillEmptyAmmoSlot := Tables.fillsEmptyAmmoSlot
    ammoPickup := Tables.ammoPickup
    questItem := Tables.questItem
    isPickup := Tables.isAPickup
    uniqueStack := Tables.uniqueStack }

end Lean4Terria.VoidOverflowDraft
