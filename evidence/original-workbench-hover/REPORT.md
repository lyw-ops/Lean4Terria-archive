# Ordinary workbench hover and Item36: released 2026-11-19

The production change is limited to `OriginalCandleInteraction.lean` and
`OriginalCursorItemIcon.lean`. Public caller structures and existing function
signatures are unchanged. Ownership of both modules is now released to Root.
This directory contains the new evidence; previous candle evidence was read only.

## Exact implementation

`hoverItemForTile` adds active type18's canonical style0 frameX0/18 cells to hover
coverage, returning Item36. `hover` writes noThrow2, iconEnabled=true and iconID36,
preserving icon text/push. `itemForTile` remains the three-candle Use whitelist:
49/372/646. Workbench18 never enters candle toggle, emits no edit, does not set
interactionHappened or grapple cooldown, and draws no random number in this phase.
Existing actual-target, reach, early-return, input and gamepad gates remain intact.
Other workbench styles, malformed frames and other furniture are outside this addition.

Actual desktop CIL was read from the installed Terraria1.4.5.8 executable:

- `Player.LookForTileInteractions` runs its real range and smart-target selection,
  then `TileInteractionsCheck`; the full dump is in `meta-cgtotpw2/`.
- Full `TileInteractionsCheck` returns void. For active tiles it unconditionally
  calls MouseOver and then Use; it does not filter by a candle/item whitelist.
- MouseOver IL1b75..1bbd handles type18 with noThrow2/enabled, using
  `GetItemDrop_Workbenches((frameX /18) >>1)`. Its initial actual-target test and
  common empty-text gamepad clearing tail are preserved. Style0 returns36.
- Native Use is executed too: right-click and held-button schedules below confirm
  canonical workbench frames remain unchanged, unlike candles.

Draw40 now accepts Item36. `Item_36.xnb` is **32x18**, SHA256
`3f63435ba431f0fd9ee7cb9931ff99fb130c0b6ec32e9c5369ad2aec7a854b46`.
Real Item.SetDefaults/GetDrawHitbox reports32x18, alpha0, color0, glowMask-1,
no animation and no icon pulse. Therefore native sizeLimit9999 and the reused
renderer's32 limit both give fit1 for this asset. A strict32x18 guard prevents
silently applying that equivalence to a different/larger workbench texture.

## Positive native comparison

`positive-results.json` records six exit0 commands against the final production
source: two private module compilations and four replays. The private lib is
`lean-build`; no shared `.lake/build` was written by this task.

| Data | Result |
| --- | --- |
| `meta-cgtotpw2/native.json` | 93 continuous scenarios,418 LookFor/UpdateRelease pairs,104 candle edits |
| New workbench subset | 28 scenarios,132 pairs,zero workbench edits |
| `cursor-ihqj5xf1/native.json` | 1114 complete Draw40 calls,1085 real FNA sprites,289 CursorColor updates |
| Workbench drawing subset | 203 matrix calls/198 sprites plus64 continuous-clock calls/64 sprites |
| Old `original-candle-interaction/meta-s37p3qb4/native.json` | 65 scenarios,286 pairs,104 candle edits,unchanged |
| Old `original-cursor-item-icon/cursor-qtsq6k1g/native.json` | 911 Draw40 calls,887 FNA sprites,289 updates,unchanged |

Workbench schedules cover each frameX0/18, eight pure hovers, click/hold/release,
inactive and actuated tiles, map/bestiary/nonlocal/server/paused gates, wires,
projectile651, smart selection distinct from the actual pointer, gamepad/NPC/UI,
preserved nonempty text/push7, and inclusive/exclusive edges on all four reach sides.
Lean carries state and its tile frames continuously from declared initial inputs;
native outputs never become Lean input. All ten interaction State fields, frameX,
Use sound-call count and the56-element random table/cursor are compared before
and after each original phase. The workbench frames remain0/18 throughout.

Draw comparison checks texture object identity, every13 Single SpriteInfo field's
raw bits, packed color/effects, ordering/count, cache state, independent cursor
clock and random table/cursor. The new workbench clock draws carry the same real
clock; existing46 cache operations remain the original candle regression cases.
The native methods, hitbox/default-item construction, cache and CursorColor execute
normally. FNA uses the existing recording seam that suppresses GPU flush/scissor
while preserving real SpriteBatch.PushSprite/SpriteInfo. Placeholder Texture2D
objects have independently measured asset dimensions; this is not GPU/GUI evidence.

## Compiled negative controls

`mutations.py`, `mutation-results.json`, `mutations.log`: **18/18 compiled first,
then failed at runtime**. Twelve interaction mutations cover omitted hover,
omitted left/right cells, wrong item ID, accidental workbench toggle, click-only
hover, wrong smart target, noThrow1, text/push reset, wires skipping hover and
missing empty-gamepad clearing. Six renderer mutations cover rejecting valid36,
16px fitting, wrong width/height center, wrong offset and fixed scale. The rejection
case fails by an incorrect runtime boundary; the other17 reach native-record
assertion mismatches. Compilation failures are never counted as detection.

## Scope and handoff

This validates the two helper contracts. Direct interaction schedules call full
LookForTileInteractions and UpdateReleaseUseTile, not complete Player.Update:
MouseOversClear, dropItemCheck/noThrow decay, GrabItems, ItemCheck, shared dust,
and other UI phases remain caller responsibilities. Long-distance furniture,
track interactions and other fields reset by Look are not added to State.
MouseText drawing, other workbench styles/icons, full gamepad UI and GPU display
are not newly covered. There was no GUI, audio-device, save/export or package test.

Both native runs executed physical private copies with dummy SDL and sandboxed
output. `input-integrity.json` in each run verifies original Terraria.exe,
TerrariaServer.exe and FNA.dll hashes unchanged. Actual desktop executable SHA256
is `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`.
No original installation, real saves, old evidence, Git or network was modified.

Root owns Session/Desktop/native and will run a new application build and all
original11 strict client trajectories/991ticks on the joint integration. This
task does not claim that the prior shadow_surfaces tick107 failure is already
cleared by a new full-client result. `INTERFACE.md` and `source-sha256.json` bind
this release; the two production modules are frozen and released.

Reproduce the positive replays after compiling the two modules into `lean-build`:

```sh
env LEAN_PATH=.lake/original-workbench-hover/lean-build lean --run .lake/original-workbench-hover/InteractionReplay.lean .lake/original-workbench-hover/meta-cgtotpw2/native.json
env LEAN_PATH=.lake/original-workbench-hover/lean-build lean --run .lake/original-workbench-hover/CursorReplay.lean .lake/original-workbench-hover/cursor-ihqj5xf1/native.json
```

Capture scripts create new private run directories. Mutation directories refuse
replacement; use a new isolated mutation output directory to repeat that suite.
