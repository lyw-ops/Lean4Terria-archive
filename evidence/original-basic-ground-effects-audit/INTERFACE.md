# Proposed minimal ground-effects contract (read-only audit)

No production implementation or shared-file ownership is transferred here. Root
can keep the existing public `emit(tile,x,y,fail,context,pool,random) -> Result`
and Result/PlayedSound fields for the first core expansion. The current client
cannot be considered ready until supported ground hits stop returning unsupported.

## Smallest useful implementation

1. Split three internal decisions: `tileSound(tile,fail,random)`,
   `dustAmount(tile,fail)`, and `makeTileDust(tile,x,y,context,pool,random)`.
   A pure fixed `dustType : Tile -> Option Nat` cannot implement grass/evil ores.
2. Apply KillTile's outer sound gate first. Only then select the sound request.
   Snow147 consumes Next(2) to choose48/49 even if SoundEngine's audio is disabled.
   effectOnly/stopDrops/menu/dedicated/generating skip that entire selection.
3. Dispatch the real Legacy sound branch by request.typeId. Retain existing
   attenuation/pan/volume and gates. Type0 Dig draws variation Next(3), then pitch
   Next(-10,11)*.01; type21 Tink draws only variation Next(3), pitch0; type2
   Item48/49/50 draws only pitch Next(-6,7)*.01. Retain request.style and resolved
   asset index. Desktop/native playback must use Tink assets for21, Item assets
   for2, and never select another random variation.
4. Loop dustAmount times, selecting each dust kind immediately before its real
   NewDust call. Grass2/477 choose0 or2 using Next(2), zero ->0. This selection
   still draws when NewDust is later gated/full. Never select once for the whole
   hit, or advance all choices before all allocations.
5. Preserve the shared pool/random between sound, every choice/NewDust, drops,
   terrain changes and recursive framing. Use the pre-conversion tile for all
   effects; grass becomes dirt only after this original prefix.

Core0/1/2/6/7/8/9 requires no new particle fields. Dirt0 is dust0/sound0; stone1 is
dust1/sound21; grass2 is dust0/2/sound0; ores6/7/8/9 are dust8/9/10/11/sound21.
All use3 requests for fail and10 for a successful clear. The complete table is
NATIVE_TABLE.md, with machine-readable native-summary.json and ground-scope.json.

## Grass fail: keep the current result

Current `GroundHit.changed.all (·.id.isSome)` is **correct for the checked ordinary
single-cell scope**. First35-power PickTile on2 calls KillTile(true), makes3 dust
requests, keeps active and converts2->0; next dirt hit calls KillTile(false),
makes10 requests and clears. A100-power first grass strike also uses fail=true,
because DoesPickTargetTransformOnKill forces damage0. Do not infer false simply
from `changed.isSome`, and do not change conversion to10 requests.

110 independently carried Lean scenes/550 phases/253 actual PickTile calls match
native fail and target transitions at power35/100. Furniture18/19 dispatch and
falling sand53 are excluded from that specific replay. This is not all breakability
or full client validation; caller range/active/tool gates remain necessary.

## Remaining supported-ground cases

- 25 ground-item IDs plus33 exposed/moss IDs form58 unique IDs, including furniture
 18/19 already handled elsewhere. See ground-scope.json for the actual item IDs.
- 534/536/539/625/627 use5 dust calls on fail=false and3 on fail=true, rather than10.
- Other evil/hallowed surfaces use per-iteration Next(2); ash grass633 consumes
 Next(6), zero ->dust36, otherwise237. Both branches were actually sampled.
- 627 uses dust267;628 uses dust0 in this binary. Both pass current Disco RGB as
 request.color, then set noGravity=true and noLightEmittance=true after NewDust.
 Context needs the actual current Disco color for these two types, preferably
 as an optional input that is required only by these branches. Existing
 DustParticle has no noLightEmittance field: expanding these two cases requires
 carrying that property into lifecycle/drawing, not silently discarding it.
- Paint does not participate in the inspected MakeTileDust/PlaySounds decisions.
 Native paint1/31 cases on0/1/2/6/147/161 follow the same request contracts.
 A blanket tilePaint!=0 guard would still block existing painted-ground mining.
- Birth validation does not establish UpdateDust/GetAlpha/DrawDust coverage for
 all newly introduced types, especially flame6, ice80 and moss variants. Root
 must check lifetime/render routing before claiming the full client effects done.

This is an implementation proposal with native evidence, not a release of new
production FX code. The root caller, native playback and full app tests remain
Root-owned. No workbench release files were edited during this audit.
