# Base first-night enemies — staged delivery report

The new 812-line `OriginalNightEnemies.lean` supplies original Classic Zombie3
and DemonEye2 birth, AI, physics, targeting/despawn/animation, ordinary water,
strike/contact/loot/effects, real gore lifecycle and sprite/audio interfaces.
This phase is ready for **root caller integration**, with the restrictions in
`INTERFACE.md`. Root integration and complete-game acceptance are outstanding.

Production source SHA256:
`c5c893a66372fa4885cfa737512d5a686162e8be081468c3829e5fbe8fe64621`.

## Evidence bound to that exact source

Seven privately elaborated, C-compiled and linked executables passed all 17
positive runtime invocations. All seven source-hash receipts name the SHA above.
The 35 imported artifacts and 227 link inputs are frozen and hashed; the shared
root build was not rewritten. Exact commands, logs, binaries, native input hashes
and source snapshots are in `phase2/snapshot.json`, `phase2/positive-results.json`
and `phase2/builds/*/receipt.json`.

| Test | Complete native work exercised | Result |
|---|---|---|
| Single-slot motion | 20 scenes, 9200 NPC.UpdateNPC calls | Pass |
| Shared-slot motion | 1200 ticks, 2400 NPC calls on one stream/pool | Pass |
| Audio-on motion | 23 scenes, 14640 ticks, 15840 NPC calls | Pass |
| Targeted groan bound | 32 audio-on ticks at a real 1000/999 boundary seed | Pass |
| Ordinary closed door | 1200 audio-on ticks, real KillTile/framing; door remains shut | Pass |
| Extended state | 4000 ticks: .75/1.3 scale, immunity slots0/254/255, life zero, dead/ghost retarget | Pass |
| Full HitEffect | 48 independent complete calls | Pass |
| Full NPCLoot | 8192 complete calls, all specific drop IDs observed | Pass |
| Full strike | 48 StrikeNPC_Inner, including 6 lethal checkDead/loot calls | Pass |
| Full audio-on strike | 48 StrikeNPC_Inner, including 6 lethal sound/loot calls | Pass |
| Full player contact | 48 Player.Update_NPCCollision, defenses0/14/28/100 and immunity | Pass |
| NPC rendering | 270 DrawNPCDirect /270 real FNA sprite records; 1080 GetAlpha calls | Pass |
| Gore lifecycle | 45 NewGore births, 40500 carried ticks /28293 executed Gore.Update calls | Pass |
| Gore rendering | 90 Main.DrawGore /90 real FNA sprite records; 360 Gore.GetAlpha calls | Pass |
| Sound matrix | 504 SoundEngine/LegacySoundPlayer calls with gates, busy/replaced aliases, spatial parameters | Pass |
| Defaults metadata | 2 SetDefaults metadata records: sound IDs/styles/volume and banner mapping | Pass |
| Gore boundaries | 45 complete NewGore calls: pool full/last slot, paused/generating/server, world edges | Pass |

Motion total is **30272 ticks /32672 NPC calls**, not 30272 two-slot-independent
samples. Lifecycle totals distinguish inactive carried rows from actual native
method invocations. The two defaults records are metadata checks; the generic
SoundReplay success-line label is not a claim of two extra SoundEngine calls.

Modeled physical scalars compare Float32 bits, frameCounter compares Float64
bits. RNG comparison includes all 56 table entries and inext on every step;
native fixtures start from the real seed constructor, preserving its canonical
derived inextp relationship. Body metadata, target rectangles, immunity, life,
credit, collisions, AI timers, animations, live dust, gore, dropped stack/prefix/
position/velocity and resolved sound parameters are checked where applicable.
Unmodeled native NPC fields/global systems are not silently certified by these
comparisons. Native output captures more fields than the model projects.

NPCLoot's 4096 Zombie samples actually produced 82 Shackles,17 Zombie Arms and
3 item5332 drops. The 4096 Eye samples produced 40 Black Lenses and1352 Lenses.
There are many distinct natural prefixes; native prefix pool/stat eligibility
was read rather than inferred from the crafting-only metadata catalog.

## Reference execution

Reference is the installed **desktop Terraria 1.4.5.8** executable, SHA256
`d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`.
Each capture copies it into an isolated private run and executes complete real
methods. No NPC/AI/collision/frame/contact/strike/loot/draw method is rewritten,
tail-skipped or replaced with a server method; `Main.ignoreErrors=false`.
Snapshots clone arrays/RNG when recorded. Lean advances its own state; no next
state or random sample is injected from the reference.

Initial scene is a declared 512×600 non-null tile array, floor y150, ordinary
Classic night, surface150/rock300, no special seeds/events/seasons/luck. Player0
is active at (4020,2358),20×42. NPC birth anchor is (3920,2400); the two-slot eye
starts at (3980,2300). Additional obstacles/liquid, script changes and initial
scaled/immunity fields are explicit in frozen Scenario/Replay sources.

The desktop bootstrap projects uninitialized Main and ready texture metadata
from actual XNB dimensions, and installs actual client common data. All NPC
textures/town profile metadata are initialized before their real client cctors.
Real bestiary/drop databases and localization are initialized for full strike/
loot paths; a declared monospace font supports combat text. There is no UI
font-shape parity claim. A real WorldMap supports the door's native map queue.

Draw modes run original Lighting.Initialize/GetColor and CaptureManager. An
explicit inactive managed CaptureCamera projection avoids GPU initialization.
Real FNA SpriteBatch.Draw/PushSprite produces normalized sprite records; a
recording backend omits physical GPU submission. Default lighting buffers are
black; separate GetAlpha matrices exercise colored inputs.

Sound modes run the original SoundEngine and LegacySoundPlayer with actual
ready resource identities and a recording-only FNA device. Its logical instance
state/parameters/Create/Stop/Play are retained. No physical PCM/device playback
or duration is claimed. Splash completion at water-toggle tick300 is a declared
external backend event, applied identically by both sides.

`input-integrity.json` checks original desktop/server/FNA hashes before/after
each capture. HOME/save paths point inside private runs; real save paths are
blocked in the capture sandbox. No source installation, real .wld/.plr, shared
build, existing production files, GUI or Git mutation occurred for this task.
Local private native copies are evidence only, not redistributable assets.

## Negative controls and corrected harness defects

`phase2/negative-results.json` records **13/13 compiled, linked and runtime-
detected** controls: groan bound, eye acceleration, door wait, blood count,
Zombie fragment type, rare-drop rate, Shackle prefix range, strike credit,
sprite flip, gore gravity, gore pool limit, splash busy state and death sound.
Every detection is an actual expected/native field mismatch after successful
compilation and linking. Compile failures/panics are not counted as detections.

The earlier audio-off 1000→999 groan-bound control was **undetected**, because
those audio-off fixtures did not make the changed bounded result observable.
That receipt remains in `phase1/negative-results.json`. The final audio-on
native boundary seed makes this precise mutation observable and it is detected.
An additional early omitted-groan-draw control is separate historical evidence,
not added to the final 13-control total.

The old `night-qm2f5oy7` loot capture had 56 allocation-sentinel cases and is
excluded. The fixed host resets native spawn-slot protection for independent
cases, asserts the actual allocated type and uses `night-gn5v8081` for final loot.
The first GoreDrawReplay incorrectly parsed gore as an NPC, printing panics
before a PASS. That execution is excluded. The repaired final linked replay has
zero stderr/panic/backtrace and matches all 90 sprites/360 alpha results.

## Delivery boundary

See INTERFACE for caller sequencing. Variants, Expert/Master, special seeds and
events, Blood Moon/overridden door permissions, tall gates, NPC buffs, honey/
lava/shimmer, shared text exhaustion/lethal equipped contact, global banner/
bestiary/death/map bookkeeping, status tint and whole-scene/save/physical-device
acceptance remain outside this stage. Some inputs throw explicit errors; the
root must guard other declared environmental preconditions before dispatch.

This evidence supports a narrowly scoped executable transcription, not a formal
Lean equivalence theorem, completed enemy families, or a completed Terraria port.
