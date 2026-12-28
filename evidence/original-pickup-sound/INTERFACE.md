# Pickup sound stable API — RELEASED

OriginalPickupSound.lean is frozen and its ownership released to Root. This task only added that new module and this directory. No existing shared module was edited. Source SHA256 `b999e6036caac903451d351733bc5951d04ac3e26e65434d0bc72af5bdfac554`.

```
playGrab (context : OriginalTileHitEffects.Context) (random : UnifiedRandom)
  : Option OriginalTileHitEffects.PlayedSound × UnifiedRandom
playCoin (context : OriginalTileHitEffects.Context) (random : UnifiedRandom)
  (starGame : Bool := false)
  : Option OriginalTileHitEffects.PlayedSound × UnifiedRandom
```

Both use request.x=request.y=-1,style1,volumeScale1,pitchOffset0. Grab request.typeId7,variation0 -> Sounds/Grab; Coin request.typeId38,variation0..4 -> Sounds/Coin_0..4 (not Sounds/Coins). All six real XNB files exist; exact byte sizes and SHA256 are in assets.json. Return no sound and consume no RNG for dedicated/audio unsupported/nonpositive finite global sound volume. Positive global volume clamps to1;pan0. Global coordinates bypass generation/net2/distance gates. Main menu/pause/focus/ambient volume/stopDrops/effectOnly do not add gates inside these PlaySound calls.

Grab: real Next(-10,11)*.01f, one sample,stop prior Grab then create/play a fresh instance. Coin: real Next(5) then Next(-40,41)*.002f,two samples,no Stop and no playing-state gate,create a fresh overlapping instance even for repeated same variation. Backend must use already resolved fields without drawing again. Ordinary GetItem is starGame=false. Optional starGame=true matches native Main.starGame volume*=.15 after the positive-volume gate; this is an additional private API argument rather than a change to the shared Context.

The caller still records each actual PlaySound attempt when this returns none; no resolved instance does not mean GetItem made no sound request. Scope is fixed global style1,finite engine volume and ready sound assets/backend. The helper does not create popup text or own its RNG; showItemText/GetItem branching remains Root-owned.

1952 complete native calls pass (480 matrix +1472 across four continuous sequences),with768 Grab/850 Coin instances and334 gated calls. All56 RNG cells/cursor,bitwise resolved fields,and separate backend-policy state/operations match.23 controls successfully compile to C and link before runtime rejection:21 helper mutations plus2 private backend-model mutations. REPORT.md and source-sha256.json contain scope and receipts.

Only the pure sound contract and native method/instance-policy evidence are released. Actual audio backend,cleanup timing,GetItem/request count/popup order,joint client/GUI/save/package validation are Root-owned.
