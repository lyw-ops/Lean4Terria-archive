# CombatText formal API — RELEASED

2026-11-19. `/root/scene_metrics_clock`. `Lean4Terria/OriginalCombatText.lean` is released to Root. No shared Session/Combat/Desktop/Health/caller changes by this agent. Final source SHA and binaries are bound in `audit-results.json`; `OriginalCombatText.tested.lean` freezes the exact tested module.

## Shared pool and allocation

Namespace `Lean4Terria.OriginalCombatText`:

```
State.slots : Vector Entry 100       -- fresh state: all real constructor defaults
state.firstFreeSlot : Nat            -- first inactive slot, or sentinel100
state.hasFreeSlot : Bool
state.advance : State                -- complete UpdateCombatText / every active Update
state.clearAll : State               -- only active=false, retains all other fields

Context { netMode:Int:=0, noPooling:Bool:=false, gravity:Float32:=1 }
NewTextInput { rect:OriginalForestChatLayout.Rect, color:Color,
               text:String, dramatic:Bool:=false, dot:Bool:=false }
Measure := Bool → String → Except String Vec2
-- bool is dramatic/critical font selection; Vec2 has Float32 x/y

newText state context input measure rng : Except String NewTextResult
newNumber state context input amount:Int32 measure rng : Except String NewTextResult
NewTextResult { state, slot:Nat, created:Option Created, random:UnifiedRandom }
Created { slot:Nat, entry:Entry }
```

`newNumber` performs the int overload's decimal conversion, then delegates to the string overload. Context.gravity is **LocalPlayer.gravDir**, including when the text belongs to another NPC/player. Use the actual caller's integer Rectangle and color at that exact point in the event order.

A full100-slot pool or netMode2 returns slot100, created=none, identical state/RNG and **does not access fonts**. Successful ordinary text draws two RNG samples for x/y position; dramatic text adds its horizontal velocity sample. Retain `result.random` exactly once. Do **not** retain old skip2/skip3 and also call newText. A hasFreeSlot query alone does not allocate anything: every real successful call must commit result.state to the shared pool or it will never become full.

All inactive entries retain their data. Pooled ordinary NewText does not reset velocity.x left by prior dramatic text; NoPooling=true creates a fresh entry before initialization. Gravity−1 still consumes the y random sample, then overwrites position.y. DOT finally forces vy=−4 and lifeTime40 regardless of gravity; dramatic+DOT still uses three samples and the critical font.

## Exact fonts and drawing

```
Fonts { normal:OriginalForestChatLayout.Font, critical:Font }
fonts.measure : Measure
measureText font text : Except String Vec2
DrawContext { camera:Vec2, screenHeight:Nat, gravity:Float32:=1 }
draw state fonts context : Except String (Array OriginalForestChatLayout.Sprite)
```

FontAssets.CombatText uses real **Combat_Text.xnb** and **Combat_Crit.xnb**. `Fonts.measure` iterates actual UTF16 units, including two fallback glyphs for an unsupported non-BMP character. This differs from iterating Unicode codepoints. No dimensions are approximated or defaulted to0. Resource owner must supply the real metrics/pages; an error remains an error. Full exact fixture data are `fonts.json`, `Combat_Text.font`, `Combat_Crit.font`; `font-source.json` binds the source extraction, and `font-install-integrity.json` rechecks the two installed XNB hashes. Each font has160 real pages /38636 glyphs. Root should use the normal runtime XNB resource path rather than package these source assets.

`draw` returns raw FNA PushSprite records and never mutates the pool or RNG. It draws active slots0..99 in order, selecting the critical font, measuring center/origin, drawing **four colored outlines then foreground**. It preserves original alpha/scale color multiplication order, current-gravity Y mirroring, rotation, kerning and texture pages. `font.name` determines the returned texture identity (`name.pageN`); use names matching Root's resource registry. Outputs precede the GameViewMatrix zoom/GPU transform.

There is **no independent DrawCombatText method** in this version. The entire loop is inline in `Main.DoDraw`, **IL160b..19ef**, after player chat bubbles and before PopupText. The native evidence executes a verbatim complete copy of that CIL loop, with original full ReLogic DrawString/MeasureString and FNA Sprite recording. This is **not complete Main.DoDraw / GPU window evidence**. Root owns the hideUI gate and actual world-zoom SpriteBatch matrix.

## World clock and caller obligations

`Main.UpdateWorld_FloatingText` returns early in netMode2; otherwise it calls CombatText.UpdateCombatText **before** PopupText.UpdateItemText. `State.advance` mirrors UpdateCombatText itself and therefore has no server/pause gate. Call it once at the actual world floating-text phase, not per Player.Update and not per draw. Text created before that phase is advanced during the same world update; newborn scale0 becomes0.1 (DOT0.5, clamped0.8). Caller owns pause/world-step gating.

Keep one shared pool across heal/mana, player and NPC damage, DOT/life regeneration and other owners. Creation must happen at each original owner call site before later random operations, using the then-current rectangle. Carry all entries through death; freeing only when active becomes false preserves native slot reuse and stale fields. Clear/new-world operations must distinguish fresh construction from clearAll.

Provided static colors: `damagedFriendly`, `damagedFriendlyCrit`, `damagedHostile`, `damagedHostileCrit`, `othersDamagedHostile`, `othersDamagedHostileCrit`, `healLife`, `healMana`, `lifeRegen`, `lifeRegenNegative`.

## Receipts

- `formal-replay.log`: 768 complete NewText overload calls, 288 direct Updates, 540 continuous full100-slot updates /319 creation attempts, all fields and full56-entry RNG state.
- `draw-replay.log`: 347 complete inline CIL loop invocations /13115 exact FNA sprites, including160 independent updates /23 lifetime draws.
- `controls/results.json`: **25 compiled + linked formal-source mutants, all runtime-rejected** (17 allocation/update and8 drawing).
- `game-cil-parity.json`: all21041 original game methods (20204 with IL bodies) unchanged; only one new inline-loop probe method added in private draw fixture.
- `text-w4vanda3/relogic-embedded-provenance.json`: actual desktop embedded ReLogic bytes match the reused runtime DLL exactly.

All project imports, C/object files, executable links and mutant builds are private under this directory. No shared `.lake/build`, GUI, network, Git, game installation or user-save changes. Parent owns all subsequent integration/app/GUI checks. Ownership of the formal module is released.
