# CombatText100-slot pool, full methods and inline drawing

2026-11-19. **RELEASED**. Owned formal source `Lean4Terria/OriginalCombatText.lean` and private `.lake/original-combat-text/` only. No Session, Combat, Desktop, Health, shared caller or native edits by this agent.

Formal source SHA256 **4394727de94e100779357ed22cc93ef20d040be94bf4df6932397ccc35ef157d**. `OriginalCombatText.tested.lean` freezes the exact final source. Root owns subsequent caller integration and application acceptance.

## Implemented behavior

The pure State contains a length-indexed **Vector Entry100**, keeping all active and inactive original fields. The fresh Entry matches the real constructor (alphaDir1, empty text, scale1, other values zero/false). NewText searches the first inactive physical slot. Server netMode2 or no free slot returns100 with no font access and no random samples; successful normal text draws two position samples, dramatic text a third velocity sample. Both native overloads are represented: string and Int32 decimal number.

Ordinary pooled NewText intentionally retains old velocity.x. NoPooling creates a fresh constructor entry before initialization. Inverted gravity still draws the y offset before overwriting its position. Dramatic text changes font, lifetime, vertical velocity, horizontal random velocity and rotation; DOT then overrides vy to−4 and lifetime40 even under inverted gravity. clearAll only clears active and preserves fields. Update implements alpha oscillation, DOT versus critical damping, movement order, lifetime/scale release and the critical scale write after possible deactivation. UpdateCombatText advances all100 physical entries without RNG.

The font API accepts actual resource metadata; its measurement and drawing iterate **UTF16 code units**, including paired fallback glyphs for non-BMP text. Rendering supports the exact CombatText branch: normal/critical fonts, current-gravity mirroring, four colored outlines followed by foreground, scale/alpha operation order, rotation, origins, newline/CR handling, real page/glyph/kerning and default glyph fallback. The draw helper is pure and returns raw FNA sprites. Static native combat/heal/life-regeneration colors are provided and compared.

Valid inputs are ordinary finite states, valid Unicode strings/default decimal culture, byte-range colors and nonnegative width/height Int32 rectangles. Native string-null and malformed negative-rectangle exceptions are not represented as ordinary successful API inputs. Shader/whole-client rendering and GPU output are outside this task.

## Real original source and resources

Physical installed desktop1.4.5.8 Terraria.exe SHA256:

```
d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0
```

`capture.py` makes private physical copies and invokes the **complete original CombatText.NewText(int), NewText(string), per-entry Update, UpdateCombatText and clearAll**. No measured game method is replaced or skipped. This is desktop source, not a server assembly renamed or merely run with client flags. Required font assets are actual real DynamicSpriteFont + FontPage + Loaded Asset instances; no MeasureString/NewText substitute is used.

The runtime ReLogic DLL was independently checked against the original desktop embedded resource `Terraria.Libraries.ReLogic.ReLogic.dll`: **176640 bytes**, SHA256 **06495da4a47931ee6ddd4b817c12f16c2b28802edd1875846f678a508daa1a68**. `text-w4vanda3/relogic-embedded-provenance.json` and its extracted raw embedded file preserve the proof. It equals the existing template DLL used here and by the pickup caller audit. This resolves the inherited-template provenance question by current original-byte comparison.

Combat_Text and Combat_Crit each have **160 pages /38636 glyphs**. Their complete glyphs, padding, kerning and texture dimensions were copied read-only from mana_heat's fresh native font extraction; `font-source.json` binds that exact metadata source. `font-provenance.original.json` preserves provenance; `font-install-integrity.json` independently rehashes the two current installed XNB files and confirms equality. Texture instances are real-size no-GPU containers with finalization suppressed; no pixel/GPU loading is claimed.

Every native run guards original Terraria.exe, TerrariaServer.exe and FNA.dll before/after; every guard matches. Private sandbox writes are limited to the run directory and real Terraria save locations are denied. No install, network, GUI/window, real-save or Git changes.

## Complete method matrix and independent continuity

Core original capture: `text-ebojbkan/native.json`.

- **768 complete NewText overload calls**, covering fresh/dirty first-free slots0/99/full100, server gate, NoPooling, normal/inverted gravity, dramatic/DOT combinations, both overloads and four rectangles (zero/odd sizes, negative coordinates and Float32-large positions), ASCII/CJK/newline strings and amounts0/20/−25/Int32.MaxValue.
- **256 successful allocations**; **512 full/server returns** with identical full RNG and deliberately missing FontAssets.CombatText. Those successful early returns prove the gate does not touch font resources.
- **288 complete individual Updates** spanning active/inactive, normal/crit/DOT, alpha turns, short/expired lifetimes and scale boundaries, including deactivation followed by the crit scale write.
- **540 continuous complete UpdateCombatText calls /319 NewText attempts (292 successes)** in three independently carried100-slot traces: saturation→release→reuse, pooled clear/reuse with stale horizontal drift, and NoPooling clear/reuse.

The Lean side begins from declared constructor/dirty states and seeds, carries its own100 entries and RNG continuously, and never feeds original post-tick state back to continue. All active AND inactive entries are compared after births and every update. Comparisons include every field's Float32 bits, flags, text, color, lifetime, first-free/hasFreeSlot and full56-entry RNG table/cursor. The standalone Update matrix uses its recorded declared pre-call input once per independent case, never the post-call result as continuation. All pass.

## Actual draw method name and honest scope

There is **no separate DrawCombatText method** in this desktop version. The complete loop is inline in `Main.DoDraw`, **IL160b..19ef**, inside the hideUI gate, after chat bubbles and before item popup text. `DrawSlice.cs` copies that entire contiguous CIL loop verbatim into one private probe method, including all slot/font/color/outline/gravity branches; branches remain contained and locals retain their original types. External SpriteBatch Begin/End is provided with declared identity world-zoom matrix. The loop calls the **complete original ReLogic MeasureString/DrawString/InternalDraw methods**, reaching the FNA PushSprite recorder.

This is a complete original **inline CIL block**, not complete Main.DoDraw or a GUI/GPU test. `game-cil-parity.json` verifies all **21041 original game methods (20204 with IL bodies)** retain their bodies, locals and EH unchanged; only one probe method is added. The private recording FNA retains actual SpriteInfo data while suppressing GPU flush/scissor. It is an explicit non-GPU backend seam, not actual shader/pixel output. Main.instance/Game/window startup is unnecessary for these methods. The one local player object supplies the declared gravDir.

Draw capture: `text-5vcbi_ra/native.json`.

- **324 complete inline-loop matrix executions**: both fonts, both gravities, alpha0/.6/1, scale0/.8/1.3, rotation0/+.12/−.12, ASCII/CJK/newline/non-BMP emoji fallback.
- A separate **160-update continuous pool trace /65 NewText attempts** with **23 real drawing loop invocations**, carrying its independent pool/RNG through clear/reuse and current-gravity changes.
- **347 total loop invocations /13115 FNA sprites**. Every texture/page, all13 Single fields, color/effects and ordering match bit-for-bit. Before/after pool and full RNG confirm drawing changes neither.

The formal helper reproduces both InternalDrawFast and the rotated translation×rotation path, preserving exact float evaluation order rather than reducing it to a visually similar text position. All draw cases pass.

## Formal build/link and negative controls

`build_replay.py` compiles the **actual formal source** plus UnifiedRandom/ForestChatLayout into private olean/C/object files and links a native replay executable. `link_draw.py` separately links the drawing replay against the same formal object. Project imports use only this task's private build/lib; shared `.lake/build` is neither read nor written. The final source SHA matches both build receipts.

Core binary SHA256 `833716443c94763651f84d0d4ea24ae2d5ea6800671cf438a67e75640867e9cb`.
Draw binary SHA256 `be8481c33837c706df89947166ece22fa1a4e21a355bc3e4283b20f80c94cd1b`.

`run_controls.py` applies precise mutations to the final formal source, preserves canonical module names, and freshly compiles + links every variant before execution. **25 compiled /25 linked /25 rejected at runtime**, comprising17 pool/allocation/update controls and8 drawing controls. Controls cover full/server gates; pooled versus fresh velocity; font selection; overwritten-Y RNG consumption; dramatic RNG; DOT gravity; damping/move order; lifetime/alpha/critical fade; clearAll stale fields; fixed100 slots; DOT cap; outline/foreground/font/pass/rotation/gravity/intensity; UTF16; and rotated origin translation. `controls/results.json` binds each source/binary, commands and first runtime difference. Compile failures are never counted as successful controls.

Initial development encountered record-layout syntax and a deterministic elaboration heartbeat limit; explicit Entry typing resolved the latter without increasing limits. The retained `allocation-heartbeats-build.log` is a development compile receipt, not a runtime comparison or negative-control success. The current final module and all25 variants compile normally.

## Handoff and remaining owner work

`INTERFACE.md` supplies exact API and caller clock obligations. `Main.UpdateWorld_FloatingText` gates netMode2 and runs CombatText before PopupText; State.advance represents UpdateCombatText itself. Root must place allocation at actual owner sites, remove old skip2/skip3 duplication, commit the returned shared pool/RNG, and advance only at the real floating-text phase. Root must provide actual runtime combat fonts and preserve the hideUI/world-zoom drawing layer. Caller integration, application build, complete world/client replay and GUI acceptance are **not** credited to this module-only task.

The earlier core-stage source/API receipt remains in `core-stage/`; final source adds the font/drawing API while retaining core signatures. No further task is active for this agent after release.
