# Original Player Hurt text and blood prefix

PASS and released: new `Lean4Terria/OriginalPlayerHurtText.lean` only. 2026-11-19.
No existing formal source, shared build/native target, GUI, Git state, original
installation or real player/world save was changed. Root owns all final callers.

## Exact-source receipt

`audit-results.json` binds formal source SHA256
`61958dc51a1eb1e241de6c60224c2a19df410a7a3135853ebe43a549aa1e793d`
and private replay binary SHA256
`98533cee50b9070be5bcbb6a1a8834aa2a6e51a0efd9e3b9353517caa950728a`.

| Final native input / actual method | Evidence | Formal comparison |
|---|---|---|
| 480 fixed complete Player.Hurt calls | health-fmfm_4ne/native.json | final-hurt-replay.log PASS |
| 270 continuously advanced Hurt calls + full100 text updates | same, three timelines | same log PASS |
| 720 complete Update_NPCCollision phases, each followed by full100 text update | health-ai9md687/native.json | final-caller-replay.log PASS |
| 16 additional Hurt inputs: 4 expected missing-font exceptions, 8 gated missing-font returns, 4 stoned inputs | health-rvs29iyr/native.json | final-extra-replay.log PASS |
| 17 altered formal modules successfully compiled, linked and rejected at runtime | controls/results.json | controls.log PASS |

The fixed matrix crosses text occupancy0/99/100, netMode0/2, NoPooling false/true,
Crit false/true, ordinary/immune/god/dead-direct states, odd/large defense,
Classic/Expert/Master, endurance .25, longInvince, noKnockback and directions
-1/0/+1. The first inactive text slot has an explicitly declared stale vx=1.25,
vy=-2.5; every field in all100 slots is compared. Cases have independent input
seeds 9000+index and real font metrics, not per-case expected font dimensions.

The three 90-step direct Hurt timelines start empty/full/99 occupied, share the
pool across repeated attempts, decrement the declared immunity clock and run
complete original UpdateCombatText each step. The third retained case name
`partial-headless` means dedServ=true/netMode0: the actual original NewDust still
allocates in its declared viewport. This is not evidence for dust-disabled mode.

The eight 90-step NPC caller timelines use original NPC.SetDefaults(31 or70),
one declared initial position, no repeated NPC/health/pool/RNG resets, and actual
complete Update_NPCCollision. Inputs cover99/full text, net2, all6000 dust slots
occupied, initial immunity, god mode, artificial dead=true and a non-overlap.
The private Lean driver independently retains life/immunity/pools/RNG, computes
the zero-luck DamageVar prefix and then calls the delivered formal prefix/blood.
Native answers are never fed back as subsequent model state. It is a declared
phase scheduler, not complete Player.Update or Session/AI/world movement.

Totals from retained final outputs: 496 fixed Hurt invocations,270 continuous
direct Hurt invocations,720 NPC-collision phases,990 full100 text updates,
282 text requests (278 returns plus4 expected exceptions),103 actual text
allocations,728 Dust.NewDust requests/returns and377 successful dust allocations.
All text allocations and all100 pool fields, actual damage/life/immunity, initial
dust position/velocity/scale/rotation/alpha/noGravity/frame and full56-entry RNG
tables/cursors are compared. These figures do not count immune NPC phases as
Hurt calls. Full particle lifecycle/drawing and unexported player fields are not
claimed by this receipt.

## Original source and host

Each final host loads a physical private copy of the desktop Terraria.exe,
SHA256 `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`,
with the original official FNA.dll, SHA256
`46d201f59ce6c3827414b2c2c5141c218acabda605b02e564d73ca2efb2a3171`.
This host does not rename to or replace the game with TerrariaServer.exe.

The fixture creates a real Player, executes original Main tile/NPC-data
initializers and projects one unconstructed Main instance for the limited static
phase resources. It initializes real CombatText/Dust pools. Real font objects
are constructed from the previously extracted original Combat_Text/Combat_Crit
pages/glyphs; Texture2D dimensions are declared without GPU allocation. Source
font provenance and the exact font inputs are retained here. Main geometry is
1920×1080, camera(4500,4500), player(5000.25,5000.75), dimensions20×42, life/max500,
audioSupported=false, ordinary local player0, no PVP, quiet=false, General=-1,
dodgeable=true. Raw Hurt damageSource is ByOther(8); full NPC caller supplies
actual ByNPC(0). Scope is full actual method bodies under those resource inputs,
not a full GPU Main constructor/startup or natural gameplay recording.

Only NewText(int) and Dust.NewDust receive entry/return observers. Branch widths
are widened in the private image; no return value or gameplay body is replaced.
`CilAudit.cs` audits every original body, locals and exception-handler graph,
stripping only those observer instructions and normalizing short/long branch
encoding. All20204 original method bodies match in each of the three final
hosts. Receipts: health-fmfm_4ne/cil-parity-{native,caller,extra}.json.

The native process uses a private HOME/save path and sandbox with network denied,
writes restricted to its run, real Terraria save locations blocked. Source
Steam binaries are read only to make physical copies. Every run's original
desktop/server/FNA before/after hashes match in input-integrity.json. Successful
calls have no ignored exception. Four expected font failures retain full actual
exceptions and unchanged pool/RNG/life, instead of continuing as successful hits.

## Fresh source timing and caller obligations

Authoritative fresh desktop CIL is under `health-uhur243c/`:

| Fact | Frozen path:line |
|---|---|
| creativeGodMode exits before ordinary Hurt | Player.Hurt-100665899.il:77 |
| General immunity gate precedes damage/text | same:97 |
| defense calculation, then Crit changes a different local | same:206 and211 |
| Float32 1-endurance, Double multiply, Int32 truncation | same:417 |
| crit chooses friendly/crit color; dot=false literal | same:731..755 |
| NewText BEFORE life subtraction | same:755 vs763 |
| immunity follows text/life | same:798 |
| PlayHurtSound precedes blood | same:1358 |
| nonlethal blood count is Double damage/maxLife*100 | same:1366 |
| each ordinary loop executes NextFloat before NewDust5 | same:1499 and1508 |
| lethal continuation is KillMe, not the blood loop | same:1531 |
| ordinary NPC god/immunity gates precede DamageVar | Player.Update_NPCCollision-100665799.il:21 and103 |
| NPC DamageVar earlier than Hurt | same:270 vs417 |
| StatusFromNPC only after a positive/nondead Hurt | same:421 and429 |
| normal Player.Update exits through UpdateDead before later NPC collision | Player.Update-100665742.il:1210 and1213 vs10347 |
| real dust early gates are menu/pause/loading/net2, not dedServ | Dust.NewDust-100666267.il:23,36,45 |
| defense factors .5/.75/1 and minimum1 | Main.CalculateDamagePlayersTake-100667273.il:1 (complete method) |

The raw direct Hurt/dead=true test is intentional: Hurt itself has no dead gate,
and direct Update_NPCCollision also does not add one. It does not show that normal
dead Player.Update naturally receives this damage. Root's outer dead gate stays.

The implementation emits normal (255,80,90,255) or crit (255,100,30,255) text with
actual post-defense/endurance damage. Player Hurt Crit changes font/color/random
count without doubling ordinary life damage. DOT remains false. Some Channel
uses the actual shared100 pool; full or net2 returns without font/RNG access.
NoPooling true replaces stale vx; pooled ordinary text preserves it. None keeps
the old fixed two/three samples only as an explicitly assumed-free legacy API.

`blood` preserves every loop-prefix sample even when NewDust fails: full6000
slots and net2 are jointly verified through the real caller. It returns actual
new particles and updated shared occupancy. Stoned's earlier dust1 branch is
separately tested. The caller must not create `requests` a second time.

Root integration sites read only: OriginalAngryBones.contactNpc and its
DarkCaster/DungeonSlime/SpikeBall/CursedSkull bridges; OriginalCombat.State.contact
generic fallback. The first still uses fixed text draws; the generic fallback
also omits successful client blood allocations. INTERFACE supplies the call
order and required Channel/boundary result propagation. No production caller
claim is made before Root's joint replay. Cursed Skull's later status roll must
follow the new returned stream.

## Limits and retained failed attempts

The formal module is an ordinary local General-damage prefix, not all of Hurt.
Shimmer/dodge/accessory/armor-set/Paladin/Beetle/Solar/retaliation/shader/PVP/remote
network/special-cooldown paths, KillMe continuation and real audio-supported
PlayHurtSound are caller-owned unsupported branches. These must be surfaced,
not silently coerced to ordinary damage. Spectating, DamageTracker, eye helper,
knockback and lifeRegenTime updates are also not returned by the prefix helper.
No native supported-audio, lethal KillMe, full Session, dust lifecycle or GPU
draw receipt is supplied here. Other full-game work continues with Root.

First probe failures (wrong gameMode field spelling and non-public observer
class) remain as private runs/logs. A first Lean parser error and two control
tooling failures (module search root, missing dynamic-library rpath) are retained;
none counts as a killed mutant. The final17 controls all actually compile/link
and are rejected by a semantic `uncaught exception` comparison, never a loader or
compiler error. Earlier successful diagnostic native runs are retained but not
substituted for final source-frozen runs.

`tested-source/`, audit-results.json, the final positive logs, controls/results.json,
INTERFACE.md, source-sha256.json and RELEASE.json form this handoff. Root may now
take ownership of the new formal file; this agent stops writing it after release.
