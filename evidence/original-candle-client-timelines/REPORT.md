# Original desktop candle client timelines — release

## Result and qualification

Twelve complete native captures succeeded: six declared scenarios with audio support disabled and the same six with audio support enabled. They contain **1952 consecutive update ticks**, **9760 complete stage snapshots**, **278 successful real Dust.NewDust allocations**, **10774 normalized lighting-engine calls**, **56 resolved sound calls**, and **91 individually observed legacy-sound Next calls**. No final primary run emitted `legacyException`; no requested dust allocation failed; every before/after original-file hash guard passed. The machine-derived exact counts and hashes are in `release-results.json`.

This is a native reference-data delivery, not a claim that all production replay assertions have passed. The parent owns the independent Lean/desktop integration and comparison. In particular the exported wood type7 particles, all physical item fields, and all reached sounds must remain in comparisons even if a production path currently lacks their lifecycle.

The primary captures execute the actual original **desktop Terraria.exe** through a physical private copy. To bind the existing RPC host, Cecil changes only the assembly identity to TerrariaServer and the module filename. `parity-86uhbbyu/parity.json` compares the original desktop image to the saved identity-renamed source: **20204/20204 common method bodies identical**, **zero field differences**, including canonical instructions/operands/locals and EH tables. The image is then instrumented with readonly entry/return/counter observers and new RPC helpers. No original Player/NPC/Dust/Time/gameplay method is replaced by a surrogate implementation. The private FNA device seams and managed initial-state projections below remain explicit limitations.

Original source SHA256:

- desktop Terraria.exe: `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`
- TerrariaServer.exe: `513d8295dcfd79b509ce4775ca2c725ab676ce2ccb135154a08070539a1d1eaa`
- FNA.dll: `46d201f59ce6c3827414b2c2c5141c218acabda605b02e564d73ca2efb2a3171`

The earlier Server-image client-branch capture is preserved as `run-client_pick_shadow-e2nkvndi`; it must not be presented as a desktop whole-program capture. A strict source comparison (`parity-ju3xobhu/parity.json`) found 20081 identical bodies among20157 common desktop/server methods and76 differing bodies; CaptureManager construction and several initialization/graphics paths differ. That audit motivated running the actual desktop image rather than relying on the Server image's `dedServ=false` branches.

## Primary scenario table

Each row's corresponding directory is in `batch-audio-off.json` or `batch-audio-on.json`; those indices are the canonical full paths.

| scenario | ticks each | audio off directory suffix | audio on directory suffix | genuine dust births per run | normalized lights off/on |
| --- | ---: | --- | --- | --- | ---: |
| water candle pick |152|la99k9tj|t_8_ljy8|16×29|975 /968|
| peace candle pick |152|mbofhl5t|ez_jwakt|16×242|975 /968|
| shadow candle pick |152|y43unn1t|fb3hndc9|16×29|975 /968|
| platform support + shadow |152|etfw1ypf|wrimrznl|16×7 +10×29|585 /604|
| workbench + water/peace pair |152|x6spuho1|2gye2lyq|26×7 +10×29 +10×242|1262 /1248|
| hammer support + shadow/water pair |216|j47r_zkn|3lzywuuw|9×7 +10×29|629 /617|

The three picks and support/bench scenarios hold the tool after selecting it, then release, carrying all state across152 ticks. Candle removal and physical drops occur at tick38 in each pick/support/bench run. Support removal produces both platform94 and candle5322 world items. Workbench removal produces candle148, candle3117 and workbench36, with original nested destruction and dust/audio order. The workbench scenario also frames type44 tiles at tick8; those observations remain unfiltered.

The216-tick hammer scenario uses three real taps separated by42 released ticks. Original support shapes change at ticks8/51/94. At tick51 the second slope makes the shadow candle unsupported: original nested KillTile allocates10 blue dust and spawns item5322. Third tap reaches half block. This is actual support-loss coverage. The older single-tap `client_hammer_pair` run is retained, but it does not remove its candle and is not relabelled as a nested-destruction test.

## Declared initial state and full consecutive execution

The exact input contract is in INTERFACE.md and every scenario.json. The fixture is Classic seed42 post-Skeletron world, player1 at (3246,566), initial immunity1000000, viewport1920×1080, fixed declared camera and real held-item XNB sizes. Initial 6000-slot particle pool is empty; no particle/RNG/Buff/position is reset per tick. All frames execute complete original Player.Update, the world SpawnNPC/NPC/Gore/Projectile/Item/Dust/Time methods, and the selected original DoDraw lighting portions. The full outer Main update and GPU draw are not called.

All five recorded RNGs carry independently from seed42 and export the entire56-entry table plus cursor at start and every tick: UpdatePlayers, SpawnNPC, UpdateNPCs, UpdateTime, **UpdateDust**. The original outer Main CIL wraps Dust in SwapRandom("UpdateDust"); the actual `UpdateWorld_Dust` then calls complete Dust.UpdateDust. The driver explicitly follows the established per-stage RPC SwapRandom protocol; its uncalled outer scope/restoration and stages are not silently upgraded to complete Main execution. Additional per-phase snapshots retain the actual current Main.rand table/cursor and density, and per-sound logs retain the actual UnifiedRandom instance state.

Each tick preserves all44 Buff types/times and complete physical active-item snapshots. Full physical item positions/velocities/age/delay/wet fields allow the parent to verify audio/dust sampling before drop velocity sampling. Native legacy `items` fields are retained without pretending they include physical fields.

Ordinary UI reference inequality is declared with a typed, reference-only Bestiary placeholder; its full constructor is not invoked. Main.MouseOversClear runs before every tick. `FocusHelper.IsSelectedApplication=true` is set once, matching a selected input application. This version has no `Main.hasFocus` field. Old unfocused datasets remain separate. Current source snippets and headers declare all of these inputs.

## Device/resource seams and exact limits

### Private official FNA / SDL dummy window

The process uses a physical private original FNA.dll and physical copies of the official `Contents/MacOS/osx` dylibs. Its FNA.dll.config points to those private absolute dylib paths because macOS SIP removed an attempted DYLD fallback. No original library is patched or loaded for writes. SDL video/audio drivers are `dummy`.

The same official FNA contains SDL2 and SDL3; default is SDL3, while the FNA_PLATFORM_BACKEND=SDL2 environment branch chooses the alternative. The actual SDL3.CreateWindow IL0006 call to FNA3D_PrepareWindowAttributes is replaced **only in the private copy** with integer zero. The existing conv.u8/or remains, so the ordinary1544 window flags proceed into the original SDL_CreateWindow and original FNAWindow. The actual desktop Game/Main constructors execute; this is a real hidden SDL dummy window without GPU window attributes. It is not an OpenGL/Vulkan window or a full GPU GraphicsDevice startup. Default SDL3 ProgramInit and the platform backend itself are not replaced.

### One-time managed resource projection

Original initialization is run in dedicated mode, before declaring client-branch state. Missing managed graphics resources are installed once:

- Item textures use real original XNB width/height data for the declared item set, real Asset<Texture2D> instances with Value and Loaded state. Texture2D is an unconstructed managed shell holding dimensions, with no GPU pixels.
- A real original `AssetRepository(null,null,false)` and original Request<Texture2D>(DoNotLoad=0) cache214 TownNPC,697 primary NPC and one noise asset. Each is a real Asset containing the real XNB dimensions plus Loaded state. TextureAssets.Npc entries refer to the actual prepared assets. Main.Assets' internal dictionary is not patched; TownNPCProfiles and NPC.FindFrame run their original CIL against these managed inputs. Independent resource auditor evidence is under `.lake/original-client-asset-bootstrap-audit`.
- The original inactive DD2 CrystalDestructionColor, CrystalDestructionVortex, CrystalWin and MoonLordShake shader/filter registrations are made through their actual APIs and original parameter chains. Their ordinary inactive branches execute; no active GPU shader behavior is covered.
- When Main.Map is null, original new WorldMap(maxTilesX,maxTilesY) constructs an empty managed map cache. mapEnabled stays true; framing is not skipped.
- The original CaptureManager created during dedicated initialization lacks a camera. A one-time explicit **managed inactive camera projection** supplies a real CaptureCamera runtime-type shell, new object `_captureLock`, real Queue<CaptureChunk> `_renderQueue`, null `_activeSettings`, default/null GPU fields, CameraExists=true, CaptureModeDisabled=true. **Full CaptureCamera ctor is not invoked.** The original IsCapturing getter remains untouched and returns false for this declared inactive state. Resource audit separately checked nonnull CaptureSettings makes it return true. This is not a successful full desktop capture-camera GPU constructor.
- Original TorchID initialization is used. ChildSafety.Disabled=true is a declared content setting. Existing caller fixture sets showItemText=false to avoid font-dependent pickup text; no font/GPU popup rendering is covered.

These are once-only declared fixtures; none overwrites internal gameplay state every tick. The cold failures that identified them remain preserved.

### Audio-supported recording backend

AudioOff declares original SoundEngine.IsAudioSupported=false; original SoundEngine early-return gates run and consume no legacy-sound samples. AudioOn declares it true, soundVolume/ambientVolume1, selected-application focus true.

AudioOn supplies a one-time managed LegacySoundPlayer initial-state projection: exact native sound-array lengths read from original constructor CIL, actual dynamic TrackableLegacySoundCount, Loaded sound Asset shells, original-sized instance arrays, real Lists, and a real original SoundPlayer ctor for its empty tracking collection. SoundEffect values have no waveform/device resources. No `LegacySoundPlayer` ctor/audio-loading or full physical playback is claimed.

Only private FNA SoundEffect.CreateInstance and SoundEffectInstance Volume/Pan/Pitch/State/playback members are replaced by a recording device backend. It constructs the correct SoundEffectInstance runtime type, begins in Stopped, preserves property values and transitions Play/Resume→Playing, Pause→Paused, Stop/Dispose→Stopped, and records which original sound-array asset was selected. It does not emulate clip-duration completion, full DSP, buffer loading, actual auditory output, or arbitrary state-gated long-running sound semantics. Reached ordinary dig/item/menu/grab branches are preserved in the data, including their full original gates/random/order/parameter CIL. Unsupported future sound branches must retain an explicit boundary rather than assume this backend covers all audio.

No SoundEngine/LegacySoundPlayer algorithm is replaced by dummy random skips. The original legacy catch body remains and a readonly observer records its exceptions. All final primary runs have zero exceptions.

## Exact native sound diagnosis

Normal-focus water tick8 (`run-client_pick_water-t_8_ljy8`) provides a concrete full-stack sound/RNG trace:

1. soundSequence2 Item style1 request at Player cursor26.
2. Original style1 variation Next(3)=0 →cursor27, keeping SoundItem1.
3. Original ordinary-item pitch Next(-6,7)=3 →cursor28; actual pitch bits1022739087 (float32 .03).
4. Original AddDamage sample →cursor29.
5. soundSequence3 dig: Next(3)=2 →cursor30; Next(-10,11)=4 →cursor31; resolved SoundDig2 with exact volume/pan/pitch bits.
6. Three real dust requests consume31→38→45→52 before the later lifecycle.

The prior parent AudioOn tick8 Lean50/native52 difference is accounted for by the **two original Item1 samples**, not a guessed extra dig sample. `LegacySoundPlayer.PlaySound` original IL04ab..04c6 selects1/18/19 via Next(3); IL0738..074b uses Next(-6,7)×.01 for these styles. The parent was given this independently observed order and is responsible for its formal implementation.

Tick3 menu12 now resolves SoundMenuTick with focus true, without consuming RNG. Old `xugi0_6c` had IsSelectedApplication=false, so the original menu gate returned null; its remaining native state remains valid under that different declaration.

## Observational checks and retained failures

- `inspect_run.py` validates finish sentinel, all five complete tables, all44 Buff arrays, exact five-phase sequence, no legacy exceptions, balanced full-state per-sound RNG observations and original input-integrity hashes. `build_release.py` revalidates all12 runs, verifies actual desktop source/focus/audio flags, preserves original data and creates hashes/counts only.
- `parity-86uhbbyu` verifies identity rename did not change any original body/field.
- `run-client_pick_shadow-xugi0_6c` versus final `fb3hndc9` has exactly equal start state and all152 native rows, despite the extra final observer/normal focus; the only intended sound difference is the declared menu gate. `run-client_pick_water-ljjn5f1k` and `t_8_ljy8` likewise have identical native start and152 rows. These observations support recorder non-interference for those paths; they are not a universal proof.
- Source world/exe/server/FNA hashes are checked before/after each private run. The native process cannot read the original Steam tree or real Terraria/My Games save trees and can only write inside its own private directory. Source files and official dylibs are physical private copies. Compiler outputs are likewise constrained to the private directory.
- Early failures are not primary evidence and are not deleted: TownNPCProfiles/Main.Assets and NPC texture cold exceptions; missing inactive shader filters; null capture-camera; missing map cache; private SDL dllmap / GPU-window attribute cold failures; initial sound-array/SoundPlayer dependencies; a wrong guessed Main.hasFocus compile error; and the first per-catch observer's invalid half-open EH boundary causing old Mono JIT assertion in `run-client_pick_water-zw52fs9a`. The corrected observer updates shared TryEnd/HandlerStart boundaries and all12 actual runs complete. Original gameplay never gained an exception-ignore recovery.

## Remaining boundaries / ownership

Not covered here: full desktop UI or screenshot acceptance, complete main outer/world/net/liquid stages, DrawDust sprite batching/culling, GPU assets/filter execution, final propagated lightmap equality, real acoustic output/clip duration, arbitrary audio branches, all tile types/paint/game modes, exhausted pool and out-of-viewport gates in these continuous fixtures. The latter primitive gates retain their separate earlier TileHitEffects evidence, not a new full-client claim.

This delivery writes only `.lake/original-candle-client-timelines`. It makes no production source changes, no original install/save writes, no visible user windows, no Git operations and no network/API calls. It releases the evidence directory after manifest generation; parent owns all production integration and any subsequent dataset comparison.
