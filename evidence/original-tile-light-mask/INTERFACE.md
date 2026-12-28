# OriginalTileLightMask

Standalone mask predicate leaf for desktop 1.4.5.8. Imports `Init` only. It is not wired into the shared scanner or renderer.

`Lean4Terria.OriginalTileLightMask` exposes:

- `Tile`: the actual normalized native getter values `active`, `typeId : UInt16`, `invisibleBlock`, `inActive`, `slope : UInt8`, `liquid : UInt8`, `lava`, `honey`.
- `Context`: actual initialized, non-null `Main.tileBlockLight`, `TileID.Sets.CrackedBricks` arrays and scanner instance `_drawInvisibleWalls`.
- `lightIsBlocked : Context → Option Tile → Except Fault Bool`.
- `getTileMask : Context → Option Tile → Except Fault UInt8`.
- `getMaskMode : Context → (Int32 → Int32 → Except Fault (Option Tile)) → Int32 → Int32 → Except Fault UInt8`.
- `Fault.nullReference` and `Fault.indexOutOfRange` correspond to the actual native exception classes. Arrays are checked at the real lookup sites; no eager type validation.

Mask values are 0 none, 1 solid, 2 water, 3 honey, 4 cracked brick. `LightIsBlocked` evaluates active, block table, then invisibility/draw flag. `GetTileMask` calls it **before** the later type-131, actuator and slope predicates. Only a solid tile indexes CrackedBricks. Otherwise the liquid amount must exceed 128 and lava must be false; honey chooses 3, the remainder chooses 2. Native shimmer getter state therefore follows the actual mask branch rather than a guessed new mask.

Supply `tile.liquid` as the amount. `liquidType(int)` is the native kind setter; it is not the amount. The probe records native getters after setters normalize their packed state. The caller must derive these fields from its real grid, rather than fabricate sparse-air or default flags.

The grid provider obtains one actual tile or a real coordinate/global-array fault. `none` represents a native null tile, **not** an allocated air tile. Do not convert unknown/missing grid entries to air. The pure wrapper calls the provider once in its definition and propagates its failure; the replay does not claim a dynamic pure-function call-count measurement. Actual `GetMaskMode` grid/native-null/coordinate behavior is separately captured for 11 cases.

The real methods have no RNG/float work. Scanner random advancement, light-source colors, tile scanning order, `ExportTo`, light maps, Engine temporal phases, minimap, gameplay AddLight sources, shared renderers/GPU and other lighting modes remain separate tasks. In particular `TileLightScanner.Update` advances its random seed; this leaf does not replace it. Static arrays that are null are outside the DTO contract. Arbitrary corrupted-table/global object states are not claimed fully native-tested.

Native identity: unmodified physical desktop executable SHA-256 `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`, module MVID `session-redacted`; method tokens GetMaskMode 100672128, GetTileMask 100672129, LightIsBlocked 100672132. Current capture runtime is .NET 8.0.0, integer/bool scope. This is not a shipped-Mono floating point claim.

Private reproduction from repository root:

```sh
python3 -I .lake/original-tile-light-mask/capture.py
python3 -I .lake/original-tile-light-mask/build.py NEW_BUILD ReplayMask.lean
.lake/original-tile-light-mask/NEW_BUILD/ReplayMask ABSOLUTE_CORPUS_JSON
```

Every build directory is new; every native run physically copies original inputs, uses a private HOME/write jail and compares installed binaries and real-save tree hashes before/after. Do not clean failed attempts. The release pins the particular existing corpus/build/negative outputs; a new run is new evidence.
