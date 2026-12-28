# OriginalTownNpcAI — report

## What is transcribed

`NPC.UpdateNPC(i)` for an ordinary town NPC (Merchant 17, Nurse 18, Arms Dealer 19, Dryad 20, Guide 22,
Demolitionist 38, Dye Trader 207 and every other non-special town type): the frame wrapper (gravity factor,
`gfxOffY` easing, immune countdown, gravity, velocity dead zone, `CheckDrowning` on dry land, `CheckLifeRegen`,
`UpdateCollision` with the town-NPC platform fall-through and stair-fall rules, `FindFrame`), the whole of
`AI_007_TownEntities` apart from the attack and shimmer states (defense from progression, home tile, resting spot and
chairs, teleport home when nobody sees, the danger scan and flight, being talked to, idle / walk / pause / sit / talk /
chat / game / furniture states, ledge and stuck handling, jumps, doors), `WorldGen.OpenDoor` / `CloseDoor`, the Shop
button table (`NPCInteractions.Initialize`) and the Nurse heal (`GetNurseHealCost`, `NPCChatText_DoNurseHeal`,
`Player.BuyItem` through `OriginalMerchantShop.buyItem`, `DelBuff`, `HealEffect`).

IL was read from folded listings (`il/fold-*.txt`, produced by `tools/IlFlat.cs` + `tools/fold.py`, a symbolic stack
folder; reading aid only). `il/il-*.txt` are LeafKit's raw dumps.

## Evidence

`RELEASE.json` (LeafKit), `captures/` (arm64 and x86_64 corpora), `negatives/`. Each `frames` case declares a world
(ground, houses with doors, chairs, tables, torches), town NPCs (type, position, home), hostile NPCs (static),
players (position, `talkNPC`), weather and time flags and a `Main.rand` seed, then runs `frames` × `UpdateNPC` over the
town slots; every frame compares all 45 recorded fields of each town NPC, `Main.rand` (56-entry table + cursor),
`NPC.gravity` and the door tiles (active, type, frame).
Families: day wandering (7 types), night return with teleport (6), night return with a watching player (walks through
doors, opens and closes them; 8), day with doors on both sides (4), rain (2), being talked to (2), a hostile NPC nearby
(3), three residents in one town, steps, a homeless NPC, and random towns (1–3 houses, 1–3 residents, optional hostile
NPC, day / night / rain, talking players).
Targeted corpus `extra` (`gen_extra.py`, 122 cases, arm64 = x86_64 byte-identical), written for the survivors of
negatives n2/n3: a resident on its roof above the home column at night; the only chair exactly 7 tiles from home; the
player standing in the doorway the resident walks through (CloseDoor refused); a one-tile step under a ceiling (StepUp
refused, no jump: the stuck counter reaches 30); a three-tile wall (-6 jump) with a ceiling in row ay-6 (outside the jump
test, hit by one pixel: vy = 0.01); a town above the surface (gravity factor floor 0.25); residents with breath below
200; residents 15/16/17 tiles above home by day (platform fall-through); sloped platform stairs at home-floor level by
night (stair fall); a slope walked into a two-tile wall, also by a hurt resident fleeing a zombie (flight speed puts the
feet in (20, 21] px below row ay at the step-jump test); work benches (IgnoredByNpcStepUp) on the path of a resident below
its home; 48 eight-room towns, one resident and one player per room (talk-to-player draws; each case ends at the first
emote, so each is one race between Next(1200) and the [1/1200, 1/1100) band); the Dye Trader next to a zombie (attack
draw Next(2)); Nurse heal boundaries (debuff of exactly 60 ticks, Skeletron with the evil boss, life exactly a quarter).
The probe gained two optional inputs for it (tile column 7 = slope 1..4 / half brick 5; NPC `breath`); the replay reads
the shape and streams `.gz` corpora.
Heal cases: life, max life, debuffs (removable or not, above / below 60 ticks), coins in inventory and bank, progression
multipliers; cost, life, dialogue, buffs, every coin slot, `Main.rand`, `HealEffect`, the achievement payment.

## Host notes (private Mono host)

* `Main.dedServ = true` so that `FindFrame` uses a frame height of 1 (no textures headless); the Lean `World.frameHeight`
  takes the real height on the client. Nothing else on these paths reads `dedServ`.
* `Main.sittingManager` is created (null headless).
* Cecil patch (`Patch.cs`): `AchievementsHelper.HandleNurseService` body replaced by a recorder (achievement side
  effect; `Main.Achievements` does not exist headless); `Player.HealEffect` gets an entry recorder (body runs);
  `CombatText.NewText(Rectangle, Color, string, bool, bool)` body replaced by a recorder (UI text measured with font
  assets that do not exist headless).

## Findings

* `WorldGen.genRand` is `Main.rand` during play (`get_genRand`: `ldsfld Main::rand`), so `CloseDoor`'s frame roll
  shares the NPC stream.
* The walking speed clamp of the left branch compares against `+maxSpeed` (IL_2732..2778), so a leftward walk is never
  clamped; kept as in the IL.
* `PlotLine` never plots its end point; `PlotTileLine` works in `double` (`Vector2D`).
* Lean `do` hoists `(← …)` out of `if a && (← x)` and `else if (← x)`: every conditional draw and `OpenDoor` attempt
  is written as nested `if`s (a negative control re-introduces the hoisted form).

## Negative controls

67 mutants (tier float: 5 float, 13 boundary, 34 constant, 11 flag, 8 order). After the `extra` corpus every mutant is
detected except: two equivalences with mechanical checks (`walk-overspeed-x-only`: ±0 · 0.8f keeps the bits,
`checks/overspeed_vy_zero.py`; `walk-turn-localAI3`: dead store overwritten by the next statement,
`checks/localAI3_dead_store.py`) and one hole that is unreachable in scope (`danger-range-200`: no accepted town type
has DangerDetectRange −1, `checks/danger_range_default_unreachable.py`).

## Limits

Attack states, the Nurse healing NPCs (state 13), emote picking, party dances (state 6), town pets / slimes / critters
and special types (`unsupportedType`), liquids and swimming, buffs, multiplayer, tall gates, pressure plates, conveyor
belts, the block reframing of `WorldGen.TileFrame` after a door change, inactive tiles' stale types (`OriginalWorld.Tile`
has no type for an inactive tile; no transcribed path reads one in the covered worlds), hostile NPCs moving (the
cases keep them still; only town slots are updated).
