# Basic ground effects audit — complete, no production edits

**Confirmed release blocker:** the newly enabled client FX path calls the existing
five-tile TileHitEffects helper on ordinary ground. Dirt0,stone1,grass2 and
ores6/7/8/9 return unsupported; Runtime.blocked then stops terrain/drop processing.
`Counterexample.lean` / `counterexample.log` reproduce all seven using production
helpers. Root should expand the supported contract and validate it before a new
package. This audit does not change or disable the effects path.

All writes are under this new directory. The audit read Mining/Bank/Runtime/FX;
no Mining,TileHitEffects,Bank,Chest,Session,Combat,Desktop,native or previously
released workbench source/evidence was edited. Reviewed source copies and hashes
are in source/ and reviewed-source-sha256.json.

## Source scope and first implementation

OriginalMining has25 `groundBlocks` entries and33 additional grass/moss/exposed
IDs,58 unique IDs total. Furniture18/19 already dispatch to existing object logic;
falling sand53 also has a separate native projectile consequence. ground-scope.json
records the exact IDs, drops and exposed targets. It also shows that mining itself
does not reject painted ground, unlike the current FX helper.

For the first common ground expansion:

| Tile | Sound | Dust request type |
| --- | --- | --- |
| Dirt0 | Dig0 |0 |
| Stone1 | Tink21 |1 |
| Grass2 | Dig0 |one Next(2) per particle: zero ->0, otherwise2 |
| Ores6/7/8/9 | Tink21 |8/9/10/11 respectively |

The minimal proposed API is in INTERFACE.md. Public emit/Result can stay stable;
internals need independent sound selection, dust amount and per-particle selection
with RNG. Tink is not an alias for Dig: its real Legacy branch consumes only one
variation draw and has pitch0. Dig consumes variation plus pitch. Snow147 selects
Item48/49 using Next(2) before SoundEngine, then Item48/49/50 use the normal item
pitch Next(-6,7). The native playback dispatcher must preserve these asset families.

## Grass conversion: the current fail inference passes

The requested concern that grass conversion must use fail=false was checked and
is **not the behavior of this original**. On the first copper35 strike:

1. Native PickTile calls KillTile(50,100,true,false,false) while type is2.
2. Native makes3 dust requests, selecting0/2 separately before each NewDust.
3. It leaves the tile active and changes type2->0 in KillTile's fail branch.
4. The next dirt strike calls KillTile(false), makes10 requests and clears.

The100-power grass case also converts via fail=true; native
DoesPickTargetTransformOnKill sets its damage to0 before AddDamage. Full CIL:
PickTile IL0205..020a, DetermineDamage IL003e..005e, KillTile IL05a7..0693.
Thus `ground.changed.all (·.id.isSome)` currently gives the correct value. Changing
it to treat any changed tile as a successful clear would introduce an error.

GroundFailReplay.lean compiles the reviewed Mining snapshot privately and starts
each scene from only its declared tile,power,empty hit cache and synthetic grid.
It independently carries its own tile/cache, never replacing them with native
outputs. **110 scenes /550 phases /253 actual PickTile calls** match native fail
and target transitions at35/100 power. Furniture18/19 and falling sand53 are
explicitly excluded from this single-cell replay. See ground-fail-replay.log.

## Actual native sampling

Final capture: **removal-92u5mgjd/native.json**.

- 292 complete original KillTile calls, every call returned normally with a prefix
 snapshot. Covers all58 IDs, fail true/false, client and audio-off; extra12-type
 matrices cover full pools,paused and effectOnly.24 further cases cover paint1/31
 on0/1/2/6/147/161. Tile frame(0,0),position(50,100),world120x260,surface80,Classic.
- 116 continuous native PickTile schedules,580 declared phases and261 actual
 active-target calls. Native tile,hit cache,dust slots and random state carry
 between calls. Calls stop once the target is inactive. No native exceptions.
- For the292 complete KillTile prefixes: **1722 MakeTileDust/NewDust calls,
 1650 births,339 per-particle selector draws,280 sound requests and164 resolved
 native sound instances**. These are prefix sample counts, not whole-client counts.
- analyze.py validates CIL-derived per-type request/count rules against every
 native prefix, selector bounds/value/full-table transitions, actual Legacy
 sound family/index/pitch/random transitions, default request fields and post-
 NewDust property changes. All pass in analysis.log. It is a trace contract
 validator, not a new Lean FX implementation or an integrated app comparison.

NATIVE_TABLE.md lists every type's sound,dust choice,bounds and post-write behavior;
native-summary.json includes each individual case. Native sound entry/return,
MakeTileDust entry/return, NewDust entry/return, random choices,prefix snapshots
and final target states remain available in the raw JSON.

Main.Initialize_TileAndNPCData1 **and2** execute to establish real moss flags.
A private real AchievementManager with a BULLDOZER/Pick condition is initialized;
successes can execute original HandleMining instead of failing on an empty fixture.
Current Disco input is explicitly123/45/67; maxDust6000,screen(0,900),1920x1080,
soundVolume0.7,child-safety Disabled,mapEnabled=false. Seeds are declared in JSON.

## Less obvious required cases

- For534/536/539/625/627 the successful dust count is5; failed is3. The other checked
 types use10/3. It is not always a single common10/3 loop.
- Grass2,23,25,37,58,109,204,477,492,661 draw Next(2) inside each MakeTileDust call.
 Ash grass633 draws Next(6), zero ->36, otherwise237; all six rolls occur in the
 final sample. WorldGen.genRand returns Main.rand in this binary.
- Full/paused creation does not erase those selector draws. NewDust can return6000
 without its creation draws, after MakeTileDust already consumed its choice.
- 627/628 pass Disco RGB as request.color and then set noGravity and
 noLightEmittance. The current common DustParticle only has noGravity.627 requests
267;628 really requests0 here. A port must preserve the second flag through later
 stages, and source the live Disco color rather than a constant from this fixture.
- Paint1/31 does not change the checked ground request contracts. Frame-dependent
 furniture/styles and other painted variants are not newly claimed by the sample.

## Evidence boundaries and fixture corrections

The code runs physical private Terraria copies with the existing FNA device seam.
Original KillTile/PickTile/sound/dust algorithms are not replaced. Recorder hooks
observe entry/return/prefix; MakeTileDust/PlaySounds random call sites forward to
the real original UnifiedRandom.Next and return its exact result. FNA only keeps
recording sound instances/volume/pan/pitch while suppressing real device playback.
There was no window or actual speaker test. Native algorithms and renderer
presentation after birth have not been ported or independently compared here.

Early setup attempts are preserved and excluded: capture.log had a C# local-name
conflict; capture2.log instantiated Item instead of Main.item's actual WorldItem
element type; capture3 had incomplete moss initialization and an uninitialized
achievement tail. capture4 fixed those; capture5 added paint/disco/noLightEmittance;
capture6 added direct original RNG-choice observations and is the final receipt.
No caught exception from these earlier runs is counted as a successful trajectory.

Each run's input-integrity.json checks installed Terraria.exe,Server and FNA hashes
before/after. All match. Desktop source SHA256 is
`d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`.
The sandbox permits writes only under its private run and denies real Terraria
save reads; Program.SavePath and achievement manager paths are private. No GUI,
real saves,network,Git,full-app build,packaging or user files were changed.

**Audit released:** Root owns the implementation, its joint client/native replay,
new dust lifecycle/drawing checks and package/GUI acceptance. Existing full11 UI
passes do not validate this future expansion. source-sha256.json freezes this audit.
