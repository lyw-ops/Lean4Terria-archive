> **2026-11-18 下午更新（根会话）**：本模块已接入 Session/Desktop 正式调用链，见 `.lake/forest-desktop-integration/selected-clock/REPORT.md`。下文“pending root integration”各项已处理；其中“Drop/throw … LastNonOverridenSelection”一段按 IL 更正：丢弃读的是 `selectedItem`/58，该 getter 只有手柄轮盘使用。

# Selected-item caller handoff

`Lean4Terria/OriginalSelectedItemState.lean` is independent of Session/Desktop.
The Root froze build420 before integrating this new module. Do not describe its
runtime gameplay integration as complete.

## Persisted state and inputs

Persist one `OriginalSelectedItemState.State` in Session:

```lean
{ selected := 0, hotbar := 0, buffered := none, overridden := none }
```

These are the actual native constructor values (None corresponds to native−1).
`selected` is the effective inventory index; `hotbar` is the remembered hotbar;
they are distinct from the UI's requested slot. Do not rebuild this state from the
current UI value on every tick.

For each update supply `Input`:

* `inventoryAir`:59 IsAir values for inventory0..58; index58 is the native cursor
  inventory mirror. Ordinary carried inventory0..57 plus the correctly timed cursor
  mirror gives these slots. The state machine itself does not perform that mirror
  assignment. Keep Main.mouseItem.IsAir separate as `mouseAir`.
* `context`: itemAnimation, itemTime, itemTimeMax, reuseDelay, channel,
  pendingItemReuse, controlUseItem, releaseUseItem, blockMouse,
  lastItemUseAttemptSuccess, afkCounter and afkCounterForKiting.
* `localPlayer`: reference identity with Main.LocalPlayer in native; true for the
  Root's local single-player path.
* `fallbackOverride`: the actual non-mouse PickItemSelectionOverride result, or
  None when SmartSelect and auto-kiting are explicitly off. This module does not
  implement those two algorithms. Their result and any picker side effects must
  be resolved at the real picker call, after Select's AFK reset; do not precompute
  an auto-kite decision from stale pre-Select AFK counters. Root currently keeps
  these modes outside support.

UsingOrReusingItem is **itemAnimation>0 OR reuseDelay>0 OR channel OR
pendingItemReuse**. ItemTimeIsZero is strictly itemTime==0. For implemented weapons
that cannot reuse/channel, missing fields may be explicitly false with that
support boundary recorded; this is not coverage of weapons that use those fields.

## Call order and output

Player.Update calls SelectedItemState.Update at IL_1678, before ResetEffects
IL_2006 and the candle refresh. Handle hotbar Select events before this point.
Either call the two operations separately:

```lean
let selected ← OriginalSelectedItemState.select state input requestedSlot
let updated ← OriginalSelectedItemState.update selected.state
  { input with context := selected.context }
```

or use `frame state input (some requestedSlot)` / `frame state input none` when
one optional Select event occurs before Update. Write back `Output.state` and all
relevant `Output.context` fields. `menuTick` denotes the real Select sound12 call;
avoid duplicating a UI sound. `changed` denotes OnSelectionChanged, not a change of
item type within inventory58.

Pass **actual Select events**, including a re-press of the same hotbar key. The
test `desiredHotbar != state.hotbar` loses native behavior: same-slot Select can
clear buffers/overrides and resets both AFK counters even when no sound or effective
slot change occurs. A GUI click that requests the same slot is still an event.

On a real effective selection change, native resets itemTime and itemTimeMax0 and
sets lastItemUseAttemptSuccess=true. If controlUseItem is true, a buffered selection
without a resulting active override sets releaseUseItem=true. Otherwise a still
unreleased press sets blockMouse=true and controlUseItem=false.

## Persistent mouse block

Use `mouseControls priorBlock rawMouseLeft mouseInterface` for the ordinary input
branch (with controlUseItem initially false). It returns `(blockMouse,controlUseItem)`:
physical release clears blockMouse; an ongoing press preserves it and only permits
use when neither blocked nor over an interface. Persist blockMouse across frames,
and write back the state machine's new value. A UI-filtered `held=false` is not a
physical release and must not clear it. The actual TriggersSet.CopyInto branch is
IL_01c9..01ee; chat has the corresponding release rule. Other trigger sources,
stress-ball use, building mode and GUI systems remain the caller's responsibility.

## Use one effective selected item

The effective item is inventory[Output.state.selected]. Map58 to the correctly timed
cursor mirror; otherwise read that inventory slot alone. Do not OR mouseItem over
an ordinary selected slot.

Use this effective index for the actual tool/weapon update and other native
HeldItem readers, then for SceneMetrics.AddPlayerEffects at the later scene scan.
Keep the desired hotbar solely for UI/request generation. Fixing the scene while
leaving updateSelectedItem on unconditional mouse priority would retain the same
gameplay defect. Drop/throw code has separate original LastNonOverridenSelection
semantics; `State.lastNonOverridden` supplies that getter, including−1 during an
unbuffered active override. Do not substitute the remembered hotbar for it.

Busy mouse148 while selected0 remains selected0; once the gate opens it becomes58
and stores the prior selected slot. A cursor disappearing while58 remains busy
leaves58 selected until Update can restore the previous slot. Slot contents can
change while the selected index stays58; this need not trigger OnSelectionChanged.

The existing candle interface's cache timing still applies: sample this effective
selected inventory item only at the scene scan, and reuse cached candle flags at
the next Buff update. The current once-per-step-end scene scan does not reproduce
the full original Lighting state1 clock.

Pending root integration/acceptance: actual Select events, inventory58 mirror
timing, persistent blockMouse, all context writes, actual item-use index, normal
gameplay+UI regression, and a packaged-app check. No shared Session/Desktop files
were changed by this subtask.

IsAir and item type are distinct: the selection gate tests IsAir, but the later
candle scan reads the effective item type directly. The fixtures include declared
nonzero-type/zero-stack cursor inputs; normalization/mirror timing remains an
explicit caller responsibility.
