# Item icons outside the generic path — runtime interface

Scope: `ItemSlot.DrawItemIcon` as the grid calls it (contexts 7 / 41 / 42 / 43) for every item a recipe creates or
uses: `Item.GetAlpha` special types (souls, fragments, Ectoplasm, …), `ItemSlot.GetItemLight` (Disco items,
`ItemID.Sets.ItemIconPulse`, hearts / stars), glow masks (`TextureAssets.GlowMask`), the `TrapSigned` wire and
`DrawUnsafeIndicator` overlays, the 5644 frame override and the Scrying Orb's animation.

## Files

| File | Owner of the change |
|---|---|
| `OriginalForestGuideCraftGridLayout.lean`: `ItemVisual` fields, `IconRuntime`, `getAlpha` / `getColor` / `itemLight` / `itemIcon` (drawing region only) | this session |
| `Catalog.icons : IconRuntime` (one new `Catalog` field; `frame` / `update` / `Input` unchanged) | this session |
| `OriginalForestGuideCraftGridCatalog.lean`: visual data, `Built.tick` / `Built.drawTick` / `Built.withIcons` | this session |
| `OriginalDesktopGuideGrid`, `frame`, input, native | main session |

## The dynamic values: what vanilla reads, who advances it

Every value below is a vanilla global with its own update code; nothing is a sampled constant. The catalogue
carries them in `catalog.icons` and advances them with transcribed vanilla code, or the caller overrides them from
its own clock (`Built.withIcons`).

```lean
structure IconRuntime where
  /-- Main.DiscoR / DiscoG / DiscoB and Main.DiscoStyle (an instance field of Main) -/
  discoR : Int := 255
  discoG : Int := 0
  discoB : Int := 0
  discoStyle : Nat := 0
  /-- Main.gFade (byte) with its float accumulator gFader and direction gFadeDir -/
  gFade : Nat := 0
  gFader : Float32 := 0
  gFadeDir : Nat := 1
  /-- Main.essScale and essDir -/
  essScale : Float32 := 1
  essDir : Int := -1
  /-- LocalPlayer.miscCounter (Player.UpdateMiscCounter: +1, wraps at 300) -/
  miscCounter : Int := 0
  /-- Main.GlobalTimeWrappedHourly (seconds of game time modulo 3600) -/
  globalTimeWrappedHourly : Float32 := 0
  /-- LocalPlayer.AnyoneToSpectate() (5644 keeps its animated frame while spectating) -/
  anyoneToSpectate : Bool := false
```

Defaults are `Main..cctor`'s start values. Advancing them:

| Call | Vanilla | When the desktop calls it |
|---|---|---|
| `Built.tick` (existing) | `Main.DoUpdate`: `DoUpdate_AnimateDiscoRGB` (±7 per channel by `DiscoStyle`), `DoUpdate_AnimateVisualPlayerAura` (`gFader ± 0.1`, `gFade = (byte)gFader`, turning above 150 / below 100), `DoUpdate_AnimateItemIcons` | once per 60 Hz update tick (paused or not; skipped only on the unfocused-window early return at IL_0855) |
| `Built.drawTick (paused : Bool)` | `Main.DoDraw` IL_139d … IL_13f3: unless `gamePaused`, `essScale += essDir * 0.01`, turning at 1 / 0.7 | once per drawn world frame |
| `Built.withIcons (f : IconRuntime → IconRuntime)` | — | set `miscCounter` (from the player's update), `globalTimeWrappedHourly`, `anyoneToSpectate`, or replace any value with the desktop's own clock |

## Static visual data (Catalog side, from Data + XNB sizes)

`ItemVisual` gains (defaults reproduce the old generic path, so old fixtures stay valid):

```lean
  /-- TextureAssets.GlowMask[item.glowMask]: "Images/Glow_<n>" and its size; none for −1 -/
  glow : Option (String × Nat × Nat) := none
  /-- ItemID.Sets.ItemIconPulse -/
  iconPulse : Bool := false
  /-- ItemID.Sets.TrapSigned / DrawUnsafeIndicator overlays -/
  trapSigned : Bool := false
  unsafeIndicator : Bool := false
  /-- Item.shoot (lightsaber phase colours) -/
  shoot : Int := 0
  /-- Main.itemAnimations kind: vertical (FrameCount, Frame, PingPong) or the Scrying Orb's -/
  animation : Option (Nat × Nat × Bool)        -- existing
```

New texture sizes, all read through the existing `textureSize` callback (no bundled assets): `Images/Glow_<n>` for
each reachable glow mask, `Images/Glow_233` (3858's frame), `Images/Wires`, `Images/Extra_258`. They are added to
`textureNames` automatically.

## Wiring change for the main session

```lean
built := built.tick                         -- unchanged call, now also Disco / gFade
built := built.drawTick (paused := gamePaused)   -- new: once per drawn frame
built := built.withIcons fun r => { r with miscCounter := player.miscCounter,
                                           globalTimeWrappedHourly := gameSeconds % 3600 }
```

Without the new calls the icons still draw vanilla's start state (Disco red, `essScale 1`, `gFade 0`).
`IconRuntime.playerTick` is `Player.UpdateMiscCounter` if the desktop wants the catalogue to keep `miscCounter`
itself (`built.withIcons (·.playerTick)` once per player update). Exact phases, first values and the per-update
`GlobalTimeWrappedHourly` (`IconRuntime.updateTime ticks`): [REPORT-clocks.md](REPORT-clocks.md) — `miscCounter` is
the local player's counter (world updates only), not a global clock.

## API as compiled

```lean
-- Lean4Terria/OriginalItemIcon.lean (new, pure)
structure IconRuntime                                   -- fields above
def IconRuntime.updateTick : IconRuntime → IconRuntime   -- DoUpdate_AnimateDiscoRGB, then DoUpdate_AnimateVisualPlayerAura
def IconRuntime.drawTick (r) (gamePaused : Bool)         -- DoDraw's essScale step
def IconRuntime.playerTick : IconRuntime → IconRuntime   -- Player.UpdateMiscCounter
def getAlpha (rt) (type alpha : Nat) (bossBag : Bool) (c : Color) : Color
def getColor (itemColor c : Color) : Color
def itemLight (rt) (type : Nat) (iconPulse : Bool) (c : Color) : Color × Float32
def phaseColor (rt) (shoot : Int) (secondPass : Bool) : Color
def trustyPalGlow (rt) : Color

-- OriginalForestGuideCraftGridLayout (drawing region only)
structure Catalog where … icons : OriginalItemIcon.IconRuntime := {}
structure ItemVisual where … glow iconPulse bossBag trapSigned unsafeIndicator shoot scryingOrb
def itemIcon (cat : Catalog) (it : ItemVisual) (ctx : Nat) (cx cy scale : Float32) (c : Color) :
    Except String (Array Sprite)                        -- was itemIcon it cx cy scale c; only itemSlot calls it

-- OriginalForestGuideCraftGridCatalog
def Built.tick (b : Built) : Built                       -- now also catalog.icons.updateTick
def Built.drawTick (b : Built) (gamePaused : Bool) : Built
def Built.withIcons (b : Built) (f : IconRuntime → IconRuntime) : Built
```

## Remaining boundary

The Scrying Orb (5644) draws frame 0 whenever vanilla overrides its frame, i.e. in every grid slot unless
`anyoneToSpectate`; while spectating its frame follows `DrawAnimationScryingOrb.Update`, which draws from
`Main.rand`, so `itemIcon` throws there instead of guessing. `Main.DoDraw`'s `essScale` step is transcribed from the
IL; the host cannot run `DoDraw`, so it is checked only through its effect on the icons (`essScale` values set
directly).
