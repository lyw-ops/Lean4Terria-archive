# Continuous candle client captures — caller contract

This directory is evidence tooling only. It changes no production Lean/native code. Ownership is released when `source-sha256.json` and `release-results.json` are present.

## Primary datasets

`batch-audio-off.json` and `batch-audio-on.json` each enumerate six successful runs. Follow each `run` path to the immutable `scenario.json`, `native.json`, `client-events.ndjson`, `source/`, and `input-integrity.json`. The batches use the original desktop `Terraria.exe` (d52c7ea7…), `dedServ=false`, `gameMenu=false`, `netMode=0`, normal selected-application focus, and separately declared audio support. Earlier Server-image / UI-null / unfocused diagnostic runs are retained and are not substitutes for these batches.

Run a new independent capture with:

```
python3 .lake/original-candle-client-timelines/timeline.py client_pick_peace --audio
python3 .lake/original-candle-client-timelines/batch.py --all
python3 .lake/original-candle-client-timelines/inspect_run.py ABSOLUTE_RUN_PATH
```

`--server-image` and `--dedicated` exist only for explicitly labelled diagnostics. Default is desktop. Per-run source is copied before compilation. Replaying must use the same source world bytes and the complete scenario's declaration, including tile frames, viewport, inventory, all input ticks and lighting draws. No native answer or native RNG state is a production input.

## Initial state / frame protocol

- Source world is the declared private copy of the Classic seed-42 post-Skeletron world; hash is in the header. The player is index 1, tile (3246,566), immunity 1000000, initial position (x*16−2, y*16−42), velocity zero. `scenario.json` gives exact fixture cells and inventory.
- Viewport is 1920×1080. The common fixed camera is (50984,8495); every tick's camera/mouse/keys/UI/slot changes are explicit, so consumers should read those values instead of assuming them. Real XNB item dimensions are in `textures.json` / header `heldFrames`.
- Initial original world/Main initialization runs in dedicated mode; then the one-time declared client state is installed, with normal UI reference inequality and `Main.MouseOversClear` on every tick. The original Bestiary constructor is not run: its reference-only typed placeholder makes `ReferenceEquals(InGameUI.CurrentState, BestiaryUI)` false. The original `LookForTileInteractions` body runs normally.
- Initial particle pool has 6000 real Dust instances and no active entries. All successful births, including wood type 7, remain in the shared pool and are updated continuously.
- Each tick increments the current `_gameUpdateCount` by one; sets only the declared external inputs; calls `NPC.UpdateProtectedSpawnSlots`, complete `Player.Update(1)`, complete world SpawnNPCs/NPCs/Gores/Projectiles/Items/**Dust**/Time stages, then declared original extracted DoDraw lighting instructions. No liquid, WorldGen.UpdateWorld, server networking or complete GPU draw is implied.
- Named streams follow the existing explicit RPC `SwapRandom` protocol. Five comparison streams (`UpdatePlayers`, `SpawnNPC`, `UpdateNPCs`, `UpdateTime`, `UpdateDust`) each begin at seed42, carry independently, and export all 56 table values plus cursor. Dust uses its own actual `UpdateDust` stream. The explicit caller protocol is preserved; this is not a call to the complete outer `Main.DoUpdateInWorld_Inner` and does not claim to reproduce all outer scope restoration / uncalled stages.

## Native schema

`native.json` retains all legacy fields. `start` and each row contain all 44 `buffType`/`buffTime` slots without filtering and the five complete RNG states. `rows.player` is after Player.Update; `rows.items` remains its legacy slot/type/stack observation after world Items. Terrain `tilesChanged` is the unfiltered per-tick region diff, including unrelated real framing effects such as type44 in the bench fixture. Observe physical items in the event stream instead of deriving velocities from legacy `items`.

`sourceAssembly`, `sourceSha256`, `desktopSha256`, `runtimeAssemblyIdentity`, `nativeClient`, `captureCameraProjection`, `heldFrames`, and stream seeds qualify the source and fixture. Do not infer a full GPU/audio boot from `sourceAssembly=Terraria.exe`.

## Client event schema

All float components below are **unsigned IEEE-754 float32 bit patterns**, except explicitly integer positions, indices and sizes. Original full RNG objects are `{table: [56 integers], index: integer}`. Events retain original call order.

- `init`: actual flags, selected-application focus, dimensions/camera, actual item observation member names, and initial active pool.
- `snapshot`: tick and phase; complete current RNG; density; every active Dust sorted by slot; every active world Item sorted by slot; current player bits and all44 Buff slots. Exactly five phases per tick: `beforePlayer`, `afterPlayer`, `beforeDust`, `afterDust`, `afterDraw`. The label `beforePlayer` stays current while Player.Update is executing, so its nested births/sounds/light calls bear this phase. `beforeDust` is after world Items; `afterDraw` follows Time and lighting.
- `dustRequest`: original nine-argument NewDust request and pre-RNG. `dustReturn`: actual returned slot (6000 sentinel when rejected), post-RNG, and newly allocated particle **before its caller's subsequent edits**. Later snapshots expose caller edits and lifecycle changes. No requests/births are discarded.
- Particle fields: slot/active/type; position/velocity bits; scale/rotation/fadeIn bits; alpha, noGravity/noLight/firstFrame; packed color; customDataNull/shaderNull; frame rectangle; actual `GetAlpha(Color.White)` packed result. No DrawDust culling or final GPU sprite claim.
- Physical Item fields: slot/type/stack, position/velocity bits, width/height, and the native members that actually exist: `timeSinceItemSpawned`, `grabDelayTime`, `grabDelayPlayer`, `enemyGrabDelayTime`, `beingGrabbed`, `wetCount`, `wet`, `lavaWet`, `honeyWet`, `shimmerWet`. No fabricated native `grabDelayAllPlayers` alias. Birth snapshots after Player.Update precede world Items movement; `beforeDust` exposes post-Items position/velocity/age.
- `light`: raw entry to each original Lighting.AddLight overload, retained for diagnosis. Torch overloads also log the original TorchColor provider's RGB×amount, but **comparison should prefer `lightEngine`**.
- `lightEngine`: concrete original lighting engine `AddLight(int,int,Vector3)` entry. Its `x`,`y`,`rgb` are the actual normalized cell/RGB passed by original CIL, after torch palette and vector conversion. Preserve order and compare these directly. It proves emitted light requests, not equality of the final propagated lightmap or GPU image.
- `soundRequest` / `soundReturn`: actual six-argument legacy SoundEngine entry and resolved asset/volume/pan/pitch bits, full pre/post RNG, and monotone `soundSequence`. `played=false` is retained. `SoundDig:N` / `SoundItem:N` identify the actual loaded asset-array slot; their waveform is not played by this host.
- `soundRandomBefore` / `soundRandomAfter`: actual UnifiedRandom.Next bounds/value and complete instance state while inside the original LegacySoundPlayer.PlaySound. Join by soundSequence and preserve event order. A one-argument Next(n) is represented as low0/highn.
- `legacyException`: readonly observer at original catch entry, preserving the original exception and catch behavior. Final primary runs contain none; checker rejects any. The private JIT failure from the first EH observer attempt remains in its own failed run, not in the primary batches.
- `finish`: required successful completion sentinel. No exception-ignore/particle-clearing recovery is enabled (`Main.ignoreErrors=false`).

## Consumer guidance

Compare Player/Buffs/terrain/five full streams, all physical item fields, and every active particle's fields at the relevant phases. An unsupported particle/lifecycle/sound is a real boundary, not permission to omit it. Type7 wood births are intentionally retained in support/bench/hammer captures. Read `lightEngine` for RGB rather than filtering `light.overload=="rgb"`. Read all resolved sound types, not only dig: Item1, Item18/19, Grab and MenuTick are reached here.

Native sound example: normal-focus water pick tick8 emits Item1 first. Its original Next(3) and Next(-6,7) advance Player cursor26→28. AddDamage advances to29, then dig Next(3)/Next(-10,11) advances29→31, before the three dust requests31→38→45→52. Skipping only dig cannot match this frame.

The host's managed resource/camera and FNA device seams are described completely in REPORT.md. They are one-time fixture/backend declarations, not per-frame gameplay resets. Do not promote the datasets into full desktop visual/audio acceptance; parent integration must independently replay the same inputs.
