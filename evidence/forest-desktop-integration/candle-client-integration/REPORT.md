# 2026-11-19 client integration — final round closure

The user requests pause after this round for a new brain chat. Earlier active/WIP text below is historical and superseded by this final section. Overall replication remains incomplete.

## Final build and production comparison

- `final-round-app.log`: bash scripts/build-macos.sh,442 jobs, exit0.
- Current Replay elaborated/C-compiled/linked, exit0; bindings saved with executable.
- `final-round-regression.log`: lake exe lean4terria_test,368 jobs, actual executable exit0 (Tests150s).
- `client-replay-20261119-013958-56076/{summary,results,binary-receipt}.json`: **6 audioOff pass /6 audioOn fail**.

Six passing actual-desktop audioOff trajectories total976 production ticks,976 draws/988 LightTiles, including216-tick genuine hammer nested support loss. All44 Buffs, full five RNG tables/cursors, interaction/inventory, terrain/NPC, physical items, real dust/GetAlpha and ordered Dust lights remain asserted. Native raw data stays unchanged; derived headers select actual normalized LightingEngine.AddLight, including Torch overload conversion.

AudioOn first differences: three candle picks tick51 (Lean cursor7/native8), support48 (1/2), workbench43 (12/13), hammer68 (51/52). Every first-difference tick includes a real global type7 SoundGrab request and one pitch sample. Next task: implement actual pickup/GetItem sound event, gates, ordering, parameters/backend and extend the sound comparer beyond current0/21/2-style1. Do not blindly skip1. Full RNG comparison already catches the omitted call.

Earlier tick8 missing-two is resolved by new OriginalItemUseSound/Timing.willStart: Next(3) selects Item1/18/19, then Next(-6,7)*.01, before tool AddDamage/dig/dust. All six audioOn pass that point before their later failures. No whole audioOn pass or new dedicated compiled swing mutation suite is claimed.

## Latest integrated scope and releases

Preview icon/workbench/pointer/clock/cache/layers, NPC bubble Look input, mana45 shared pool/lifecycle/draw writeback/MaxMana, per-KillTile/hammer effects, candle placement sound, retained held/Dust light requests, broad basic ground Dig/Tink and tool swing are connected. Native playback dispatch0→Dig,21→Tink,2/style1→Item1/18/19 uses resolved parameters without extra RNG.

External Codex RELEASED OriginalTileHitEffects:54/58 audited ground IDs plus old3 candles;268 broad/196 core/140 old-five positive suites and18 compiled-linked runtime negatives. Ground147/161 and627/628 remain unsupported. Prefix evidence does not certify all36 dust lifecycle types. External chat acknowledged stop (cursorsession-redacted:13).

mana_heat RELEASED final12 native reference datasets:1952 ticks/9760 snapshots/278 births/10774 normalized lights/56 resolved sounds/91 legacy Next,0 legacyException and all original-file guards pass. Actual desktop d52c..., identity-only rename parity20204/20204 method bodies and0 field differences. This is reference delivery, not12 Lean passes. Managed once-only resource/camera/audio state, non-GPU official SDL3 window and FNA recording backend remain explicit seams; no complete GPU startup, outer Main, physical sound, full DrawDust/UI or propagated lightmap proof.

scene_metrics_clock's private ground lifecycle/DrawDust proposal is **not integrated**. RELEASED and stopped: only ordinary dust0/1/2/7/8/9/10/11,29 positive scenarios/3570 updates/3452 full draws/39622 sprites/336 alpha pairs and13 successfully compiled runtime-rejected controls. Full support/negatives are in its REPORT/INTERFACE and pause report. Current production drawGuideDust still has the documented draw active-writeback/culling gap; broad prefix birth tests do not solve this.

Old11 strict UI cases passed991 ticks/1013 LightTiles on no-allocation fixtures; dedicated diagnostic112 ticks is not a full desktop claim. Earlier failures/setup logs remain. GPT review12 used44644 tokens; cumulative330042. Its claimed mana45 last-light/alpha0 RGB bugs were refuted by actual native packets; do not apply them.

Current source is frozen with source copies/hashes/tested replay in `../pause-20261119-client/`. No new GUI/F5/readback/reopen acceptance, commit/push/publish or original install/user-save writes. Last truly accepted package remains selected-clock's v3.33.0 held-light-candles-preview ZIP, SHA2565e8f4f732d8b44abdd2b9189d6d4db8f95c5e99d634cd26543ecda572eac60ba. No game test window was opened this round.

New brain prompt and final pause details: `../pause-20261119-client/{BRAIN_PROMPT.txt,REPORT.md}`.

---
# Historical initial WIP log (superseded above)

# 2026-11-19 resumed client integration — WIP

The user explicitly restored the goal to active. The272-file late-pause snapshot
matched on resume; that handoff is historical, not a new pause request.

## Implemented and currently compiled

Current application build `preliminary-app.log`:440 jobs, exit0. This includes
the preview icon write adapter, ordinary workbench hover/Item36, real pointer
sprite packets and cached CursorColor, refill45 integration, and optional
tile-hit effects threaded through Session/Bank/Chest/Hammer. A later source edit
requires another build; do not use this receipt for unrelated future changes.

Root replaced the old last-layer fixed white pointer for the original-world
client with `OriginalMouseCursor` sprites. Clock and cached color update on
focused UI updates, not draws; signed mouse coordinates feed pointer/icons.
Mouse Item follows pointer, NPC hover gates Interact Icon, and EndDrawing no
longer paints another pointer above it. Default pink/border colors and real14x14/
18x18 original assets come from the independent native proof. No GUI or complete
pixel comparison of this caller is claimed.

The current NPC bubble cache is passed to Player.Look. The world emote layer
clears the previous cache, then late NPC mouse-over may select the next one.
It is not incorrectly mapped onto HasInteractableObjectThatIsNotATile.

Mana refill now exclusively consumes its5 scale samples and real NewDust45
samples. Earlier267, later contact/NPC/projectile/held effects see45 occupancy.
Lifecycle uses actual velocity/wet, sorts45 by slot, preserves the last emitted
light even when the particle expires, and saves draw inactive writeback. Light
requests are retained, not yet propagated. MaxMana has a named backend and fresh
aliases; type25 is not passed to the project's unrelated numbered sound table.

Tile effects run inside each actual KillTile prefix before drops/clear/framing.
Hammer's effectOnly dust and separate dig occur before nested framing. Runtime
context/pool/outputs survive Bank/Chest bridges; Main.rand remains one stream.
Resolved backend sounds add no random selection. **Current effect support is
only three candles and ordinary workbench/platform. Basic ground needs extension
before a release: the new explicit unsupported boundary must not replace the
existing usable mining path in a published package.** This is assigned for
native read-only audit, not claimed solved.

## Strict complete caller evidence

`replay-20261119-004844-45585/results.json`: **11/11 pass,991 Player updates,
991 declared draws /1013 LightTiles**. No tolerance flags. All prior state,
selection, inventory/cursor,44 buffs, region terrain, NPC slots and4 complete
random tables/cursors remain checked; new interaction fields remain checked.
The8 prior early icon failures and subsequent workbench107 failure are resolved.
Earlier failures are preserved in their own run directories.

This suite executes the real original Player.Update but its prior fixtures use
the no-allocation dust path. It does not prove the newly enabled full client
birth/audio/Dust integration or pointer GUI by itself.

`diagnostic-dedicated/replay.log`:112 production ticks match the successful
`run-y_pick_candle-707xxxe0` native diagnostic with **real NewDust + real Dust
updates**,16 successful29 births,852 active-particle observations and a fifth
complete UpdateDust stream (seed42). The driver additionally compares active
slot/type/position/velocity/scale/rotation/frame/alpha/noGravity, closed birth
fields and GetAlpha White. Receipt and tested bindings/generated driver C are
preserved there. **dedServ=true/audio=false: diagnostic only, not a completed
dedServ=false desktop result.** Raw native data stays unmodified; derived trace
adds only declared UI/header/texture/event paths.

## Independent released work

- Placement preview:166 calls (154 full ItemCheck +12 Tiles),92 actual writes,
  8 compiled negatives; source/API in `.lake/original-candle-placement-icon`.
- Workbench hover/icon:93 scenes418 pairs including28/132 workbench,
  1114 Draw40 /1085 FNA, old three-candle regression,18 compiled negatives;
  `.lake/original-workbench-hover`.
- Ordinary pointer:768 complete thick+normal draw pairs,3680 FNA,253 CursorColor,
  20 compiled negatives; `.lake/original-mouse-cursor`.
- Tile runtime caller primitives:8 ordering checks,4 compiled negatives and6624
  old headless compatibility frames. That old harness resets RNG per native
  baseline and is not an independent full client trajectory proof;
  `.lake/original-tile-hit-integration-audit`.
- Mana caller review/candidate plus follow-up: static wiring review and real
  slot-order correction; `.lake/original-mana-refill-integration-audit`.

## Still running / next evidence

Full regression started as `lake exe lean4terria_test`, log
`full-regression.log`; do not count it passed until the process exits0.

mana_heat owns only `.lake/original-candle-client-timelines`: full client native
captures including actual Dust/5th RNG and physical world-item fields. True
dedServ=false has passed Player/NPC/Dust but still encountered cold object
initialization in Time/Lighting; each exception is preserved. scene_metrics_clock
owns `.lake/original-client-asset-bootstrap-audit` and supplies real API objects,
without skipping original methods. Assemblies must be identified: server.exe
with a client flag is not automatically a complete desktop.exe proof; use the
desktop original or prove full relevant-method CIL parity.

External Codex threadsession-redacted is doing read-only basic
ground sound/dust audit in `.lake/original-basic-ground-effects-audit`. It has
released the two workbench production modules. Root retains shared code ownership.

GPT review12 used44644 tokens,12-round total330042. Its two claimed definite45
bugs were contradicted by actual native last-light/FNA packets; see API disposition.
No blindly applied changes. Full Lighting propagation/dCount, actual audio,
full UI/cursor overrides, separate raw mouseItem/inventory58 mirror, and signed
outside-world light sampling remain boundaries. No new tested package, GUI,
save/readback, commit, push or publication yet. No test game window was opened.
