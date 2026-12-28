# SelectedItemState — independent desktop 1.4.5.8 result

The root caller previously used `mouseItem.or inventory[desiredHotbar]` for the
effective item. Original SceneMetrics.AddPlayerEffects instead reads
inventory[Player.get_selectedItem()]. Player.get_selectedItem returns
SelectedItemState.selected; HeldItem performs the same inventory lookup. Therefore
an arbitrary cursor item does not override a busy selected weapon immediately.

Production: `Lean4Terria/OriginalSelectedItemState.lean`.
Final native: `selection-wb4a63qa/native.json`.
The original desktop Terraria.exe SHA256 is
`d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`.
Original CIL dumps are next to that capture; owning sources are Player's
SelectedItemState methods, get_selectedItem/get_HeldItem/get_UsingOrReusingItem,
PickItemSelectionOverride, Player.Update, and TriggersSet.CopyInto.

## Transcribed behavior

Constructor: selected0, hotbar0, buffered−1, overridden−1. Select changes hotbar for
slots<10. A remote player changes selected immediately. A local non-hotbar Air slot
is ignored. Other local Select events buffer the requested change, preserve the
native sound12 conditions, and reset both AFK counters even for repeated same-slot
requests. SelectedItemState.Update is reached at Player.Update IL_1678, before
ResetEffects and normal candle/Buff processing.

Update returns early for remote players or when
itemAnimation>0 || reuseDelay>0 || channel || pendingItemReuse || itemTime!=0.
When allowed, it applies a buffered selection or restores an overridden selection,
clears both pending fields, returns an Air non-hotbar selection to the remembered
hotbar, then evaluates PickItemSelectionOverride. That picker prioritizes non-Air
Main.mouseItem→slot58, then SmartSelectLookup, then eligible AFK auto-kiting.
The module implements the state machine and mouse priority; SmartSelect and the
auto-kite algorithm remain explicit upstream boundaries.

An actual selected-index change calls OnSelectionChanged. This resets itemTime
and itemTimeMax0, sets lastItemUseAttemptSuccess=true, and applies the native
controlUseItem/releaseUseItem/blockMouse branch. Main.blockMouse persists until
physical MouseLeft is released in TriggersSet.CopyInto IL_01c9..01ee. It is not
merely a one-frame use veto. See INTERFACE.md for the exact caller wiring.

## Native execution and comparisons

**46 scenarios /327 continuous Select+Update frames**, initialized once per
scenario with declared inventory IDs, default selection state and a declared
UnifiedRandom seed. Commands change cursor content, requested selection, animation,
itemTime, reuseDelay/channel/pending flags, controls and inventory context. The Lean
state is advanced from its own previous output; no native post-state becomes a
production or next-frame Lean input.

At entry, after Select and after Update compare:

* all four selection fields and selected/hotbar/hasOverride/hasBuffered/
  LastNonOverridenSelection getters;
* itemAnimation/itemTime/itemTimeMax/reuseDelay/channel/pendingItemReuse,
  controlUseItem/releaseUseItem/blockMouse/lastItemUseAttemptSuccess and both AFK
  counters, plus the original using/time-zero getters;
* complete56-entry UnifiedRandom table and cursor;
* actual sound12 call arguments; actual HeldItem type and IsAir; the three candle
  flags from the unmodified SceneMetrics.AddPlayerEffects method.

Coverage includes mouse148/3117/5322 and ordinary items alternating; busy animation,
positive itemTime, reuseDelay, channel, pending reuse and negative itemTime;
buffered hotbar requests while busy; selected58 and return to prior selections;
explicit non-hotbar prior selection and its restoration; clearing prior slots;
Air hotbar/non-hotbar/cursor cases and zero-stack cursor items; local/remote
boundaries; every use/release/block/inventory-open Boolean combination. GUI tests
here cover input state and selection side effects, not full inventory rendering.

**8 actual TriggersSet.CopyInto CIL mouse-gate cases** exhaust all combinations of
prior blockMouse, physical MouseLeft and mouseInterface, comparing the production
mouseControls helper. The caller's ordinary branch starts controlUseItem=false;
other trigger sources are outside this helper.

Select/Update execute their **original method bodies**. SelectPatch adds only ABI
wrappers that take the actual address of Player.selectedItemState, avoiding a boxed
struct copy: nested HeldItem getters must see the in-progress state changes. The
only Select-body instrumentation records PlaySound12 and forwards to the original
SoundEngine. The mouse input probe is an exact original CIL slice with external
branches mapped to return. No expected selection algorithm is rewritten in C#.

Capture uses fresh private Terraria/FNA copies, sandbox writes limited to that run,
private SavePath and blocked real Terraria-save reads. The final run's
input-integrity.json records equal before/after hashes for installed Terraria.exe,
TerrariaServer.exe and FNA.dll. No GUI window, external API, commit or push was used.

## Verification and scope

The standalone production module builds. replay-final.log checks all phases above.
mutation-results.json and mutations/*/{compile,replay}.log record **22 compiled mutants**
that are rejected by real runtime comparisons; syntax/import failures do not count.
Mutations cover each busy gate, strict itemTime0, deferred/effective selection,
hotbar/buffer/restore/Air behavior, mouse58, AFK and menu sound conditions, release
and block behavior, timer/success effects, remote behavior and ordinary input gates.

The ordinary cursor fixtures explicitly synchronize declared cursor contents into
inventory58 before the tested phase. This does not establish the Root's complete
draw/update mirror timing. Non-mouse picker algorithms and their side effects are
not implemented. Any fallbackOverride must come from a correctly timed real picker
result, not a guessed cursor/hotbar rule. The test's default smart selection and
selectedKite−1 keep those modes off.

The Root froze shared build420 before this module's gameplay integration. The
module's standalone equality does not mean Session/Desktop/packaged-game acceptance
has passed. Known pending caller work is listed in INTERFACE.md: actual Select
events, persistent blockMouse, all context effects, effective item use, inventory58
mirror timing and the separate Lighting scene-cache clock. No shared runtime file
was edited by this subtask.

Reproduce:

```sh
bash .lake/original-selected-item-state/replay.sh
python3 .lake/original-selected-item-state/mutations.py \
  .lake/original-selected-item-state/selection-wb4a63qa/native.json
```

Fresh native capture: `python3 .lake/original-selected-item-state/capture.py`.
It prints a new private run path. Source hashes: source-sha256.json.

IsAir and type are separate native inputs: AddPlayerEffects reads type directly,
whereas selection restoration tests IsAir. The zero-stack cursor cases retain
this distinction. A caller that normalizes a stale nonzero-type/zero-stack item to
None must not claim coverage of that transient representation without its own
phase comparison. No extra implementation was opened after the pause request.
