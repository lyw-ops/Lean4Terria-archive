# Candle / NPC draw-phase caller contract

Released scope: the eligible Guide branch, ordinary mouse input, a Classic seed-42
post-Skeletron world, complete original `Player.Update` and named world methods,
complete original `HoverOverNPCs`, `InterfaceLogic2`, `InterfaceLogic4`, and the
literal emote-bubble reset instructions. This is not a complete GPU `Main.DoDraw`
or full `DrawMouseOver` front-matter replay. No production source is owned here.

## Inputs and state

`replay-inputs.json` is the machine-readable declaration/index. Each case has a
`scenario.json` and independent initial world copy. The native process advances
persistently from this state; outputs are never fed back as subsequent inputs.

Keep these fields across update/draw boundaries:

| Field | Owner / correct meaning |
|---|---|
| `tileInteractionHappened` | Actual latest Player field. It can survive held input, a release update, and draws with no Player update. It is not an OR of this render frame's update results. |
| `releaseUseTile` | Player update state; original Look clears happened only when this is already true at Look entry. Late `UpdateReleaseUseTile` changes it after Look. |
| `currentNPCShowingChatBubble` | Result from the prior draw, visible to every Player update before the next draw. Clear to -1 at the emote UI layer, not at update entry. Hover then chooses the next bubble. |
| `talkNPC`, `npcChatRelease` | Pass real prior values into Look and Hover. Existing chat plus rearmed release can permit a tile interaction despite a prior bubble; the bubble alone is not a prohibition. |
| `cursorItemIconEnabled`, `cursorItemIconID` | NPC tooltip Hover can persistently set only enabled=false. It does not reset ID. Draw-only mouse movement cannot reconstruct enabled=true. |
| `noThrow` | Apply actual Hover effect (4 for eligible NPC); tile success does not bypass Hover. |

## Per-frame order

1. Run zero or more Player/world updates. Use the previous draw's bubble and
   current chat/release values for all of them. Preserve the **last actual**
   `tileInteractionHappened` field.
2. Original early emote UI layer draws any old bubble and clears the field to -1.
   This harness runs only the exact four original clear instructions, not emote
   GPU rendering.
3. Original InterfaceLogic2 clears `Main.mouseText` for the draw. The original
   DrawMouseOver call site also clears `HoveringOverAnNPC` before Hover.
4. Run Hover even when `tileInteractionHappened=true`. Eligible NPC Hover sets
   noThrow=4, HoveringOverAnNPC=true and bubble=NPC slot. A fresh right press
   consumes npcChatRelease=false **before** checking the tile interaction flag.
   Only opening a new NPC chat/GetChat is blocked by the happened flag.
5. Store actual tooltip icon clearing before the Interact Item Icon layer. For
   this verified Guide overlap: frame intersection and `!Main.mouseText` writes
   cursorItemIconEnabled=false, preserves ID, caches the NPC tooltip and sets
   mouseText=true. Store false in Session; suppressing only this draw's rendering
   incorrectly revives the old icon when the mouse exits on a no-update draw.
6. At the late InterfaceLogic4 layer, always assign
   `npcChatRelease := !Main.mouseRight`, including blank / ineligible / UI draws.
   Do this after Hover. Do not merely rearm on release or update it only when an
   NPC consumes a click.

The actual layer order is demonstrated by full original SetupDrawInterfaceLayers:
Emote Bubbles index 2, Mouse Over index 40, Interact Item Icon index 41,
Interface Logic 4 index 42. See REPORT for fresh CIL paths and line numbers.

## Root adapter changes indicated by the evidence

At the read-only snapshot in `production-snapshot/OriginalDesktop.lean`:

- The draw-tail tileInteraction expression needs the actual current
  `scene.state.candleInteraction.tileInteractionHappened` alongside its existing
  storage/sign/unlock conditions. Do not replace Hover with a tile-success return.
- `advanceTalk` must retain Hover's release consumption and always apply late
  `!rawRight`; its early UI/dead returns must not avoid that late phase assignment.
- `currentIconDraw`'s pure preview can suppress an image for one frame but does
  not implement `cursorItemIconEnabled=false` persistence. Apply and save the
  actual Mouse Over mutation before the icon layer (or an equivalent retained
  result) while preserving the icon ID.
- Preserve prior bubble for the update loop, clear during the early draw layer,
  and then write the Hover result for the next update loop.

These are interface requirements, not a claim that the current production patch
has passed a joint replay. Root owns production changes and their validation.

## Broader tooltip boundary

The original icon-clear branch is a frame-intersection/tooltip branch after the
talkability/dead/mouseInterface gates. A non-talkable or ineligible NPC frame can
therefore reach it. `Talk.hover.effects.hovering` describes talk eligibility and
is not a general NPC tooltip-intersection predicate. Clearing only for that
effect covers the demonstrated Guide branch; it must not be advertised as the
complete original NPC tooltip/UI behavior. This task did not add a general NPC
tooltip selection or cover all preceding DrawMouseOver UI claims.

## Replay and verification

Run `python3 .lake/original-tile-npc-precedence/validate.py` to validate retained
data without launching or modifying any game. It checks all 12 success sentinels,
source/world guards, 43 Player updates, 54 draws, 474 checkpoints, all 44 Buff
slots, all 56 cells of the five exported named RNG tables and the outer table,
plus the precedence/persistence assertions.

`results.json` contains compact per-phase observations and paths/hashes.
`native.json` retains complete exported tables; `events.ndjson` retains original
entry/return checkpoints and sound requests. Those are expected outputs, not
production inputs. Named exports are UpdatePlayers, SpawnNPC, UpdateNPCs,
UpdateDust and UpdateTime. The declared scheduler also scopes Gores/Projectiles/
Items; this task does not claim full export of every possible Main RNG stream.
