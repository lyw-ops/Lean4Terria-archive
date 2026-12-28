# OriginalAccessoryMovement — working notes (G04, assigned 2026-11-20 by Root)

Task: new `Lean4Terria/OriginalAccessoryMovement.lean`; private dir here. Classic movement accessories:
running boots (runAcceleration, accRunSpeed, dust), Cloud/Blizzard/Sandstorm bottles (double jump), balloons
(jumpBoost), Lucky Horseshoe (noFallDmg), Climbing Claws/Shoe Spikes (wall slide), Frog Leg, dashes (EoC Shield,
Tabi … `DashMovement`). Read-only deps: OriginalPlayerEquipment (Effects: accRunSpeed, jumpBoost, noFallDmg,
hasJumpOption_*, spikedBoots, extraFall, jumpSpeedBoost, autoJump …; supports Hermes/Spectre/Rocket boots,
Cloud/Blizzard/Sandstorm bottle, Lucky Horseshoe, Shiny Red Balloon, Climbing Claws, Shoe Spikes, Frog Leg),
OriginalPlayerMovement (dry unequipped on-foot: horizontal/jump/gravity/finish with collision), OriginalPlayerFall
(fall bookkeeping IL_188d..1c06). Closing: per-frame native trajectories (position, velocity, jump counts, can/is
flags) for single and combined accessories; compiled negative controls; then RELEASE/INTERFACE.

Tools: safeio/dump/capture/build cloned from ../original-potion-buffs (`cp -c -p`); safeio's runtimeconfig
fallback points at ../original-potion-buffs/dump-gwjzq6ip (sha e901732d…), clone + record.
Dumps: `cur` → latest dump; flats: HorizontalMovement / JumpMovement / WallslideMovement / DashMovement /
UpdateJumpHeight / UpdateEquips / ApplyEquipFunctional `.flat`, `upd.flat` (Player.Update). `compact.py FLAT lo hi`.

## Player.Update movement order (offsets)
ResetEffects 2006 → UpdateBuffs 2281 → expiry 23c5 → UpdateEquips 248f → UpdateArmorSets 264b → … →
UpdateJumpHeight 335c → immunity loop 3361 → (brokenArmor…) → movementAbilitiesCache CopyFrom/PasteInto 3459/3467
→ 34d0: velocity.Y == 0 || sliding → RefreshDoubleJumps(); else each canJumpAgain_X := false unless hasJumpOption_X
→ carpet 357f → ropeCount → FindPulley 3649 (no ropes in test world) → pulley 3679 (skip) → … DashMovement 436d
(one call site; second at 4dc0) → RollerSkate 4a87 → HorizontalMovement 4b5e → sounds → JumpMovement 4d89 →
DashMovement 4dc0 → WallClimbMovement 4de2 → WallslideMovement 4dea → CarpetMovement 4df0 → WingMovement 5017 →
… collision 8394..8c80 → FloorVisuals 8dd8 → BordersMovement 8e19 → ItemCheckWrapped 8e4e.

## UpdateJumpHeight (100665673) — jumpHeight / jumpSpeed are STATIC Player fields
jumpBoost → jumpHeight = max(jumpHeight,20), jumpSpeed = max(jumpSpeed, 6.51f 40D051EC); empressBrooch +1.8f to
jumpSpeedBoost; frogLegJumpBoost → jumpSpeedBoost += 2.4f (4019999A), extraFall += 15; moonLordLegs; wereWolf;
stool +5; jumpSpeed += jumpSpeedBoost; mount; sticky /10,/5f; dazed /5,/2f.

## HorizontalMovement (100665676), non-mount path (read so far: 0000..0400)
chilled && oldStyleParkour → accRunSpeed = maxRunSpeed. flag = left||right; mid = (accRunSpeed+maxRunSpeed)/2f.
windPushed && CanBePushedByWind → wind term (needs Main.windSpeedCurrent; scope: windPushed false?).
trackBoost. ChangeDir(right−left) if (itemAnimation==0 || useTurn) && mount.AllowDirectionChange && !sandStorm.
controlLeft && vx > −maxRunSpeed: vx>runSlowdown → vx−=runSlowdown; vx−=runAcceleration; onWrongGround fixups;
then mount track-rider stuff (skip) → IL_0e89 …
continued (0400..12fd):
- left band 1: `controlLeft && vx > −maxRunSpeed` (02b5) → (not cart||vy==0): vx>runSlowdown → vx−=runSlowdown; vx−=runAcceleration;
  onWrongGround: vx < −runSlowdown → vx+=runSlowdown else vx=0. (then mount track rider → 0e89)
- right band 1 (063a) symmetric (vx < maxRunSpeed; vx < −runSlowdown → +=; +=runAcceleration; onWrongGround vx>runSlowdown → −= else 0).
- left band 2 (09be): `controlLeft && vx > −accRunSpeed && dashDelay >= 0`: if (vy==0 || wingsLogic>0 || mount.CanFly):
  vx>runSlowdown → vx−=runSlowdown; vx −= runAcceleration*0.2f; wingsLogic>0 → again −= runAcceleration*0.2f.
  onWrongGround: vx < runSlowdown → vx+=runSlowdown else 0 (sic, same sign test as Lean base).
  then `vx < −mid && vy==0 && !mount.Active` → SpawnFastRunParticles() (dust/sound/rand + writes runSoundDelay).
- right band 2 (0b00) symmetric (vx > mid → particles).
- else (0c41): cart…; vy==0 → decelerate by runSlowdown (vx>s → −=; vx<−s → +=; else 0);
  else !PortalPhysicsEnabled → decelerate by runSlowdown*0.5f with the comparisons done in DOUBLE (conv.r8 * 0.5).
- 0e89: windPushed flag (local3) → clamp toward wind speed (needs windPushed && CanBePushedByWind: false when
  left/right pressed and vy==0; scope: windPushed false).
- 0f0f..12d2: mount-only collisions; TryUsingDiggerCart; HeldItem 4049 → MowTheLawn. Then ret.
- RefreshDoubleJumps: isPerformingJump_DownDash=false; canJumpAgain_X = true for each hasJumpOption_X.
- SpawnFastRunParticles (776 lines): dust per boots + PlaySound + writes runSoundDelay (TODO read).
- SpawnFastRunParticles prologue: if runSoundDelay==0 && vy==0 → PlaySound(hermesStepSound.SoundType,…,SoundStyle)
  and runSoundDelay = hermesStepSound.IntendedCooldown; rest = dust by boots kind (sailDash/desertDash/coldDash/
  fairyBoots/hellfireTreads/default), Main.rand only for dust. (runSoundDelay decrement: find in Update.)

## JumpMovement (100665691)
0000..04c1: slime-mount / down-dash / mount-17 NPC stomps (out of scope: no mount, no down dash).
04c1: controlJump? else → IL_1ebe (release branch).
 pressed: sliding → autoJump=false; flag21=false; flag22 = wet && accFlipper; flag23 = !mount.Active || !cart; (slime/pogo mount bits)
 jump > 0: vy==0 → jump=0 → 1eb6; else vy = −jumpSpeed(static)*gravDir; merman…; jump−−. → 1eb6
 else: if (sliding || vy==0 || flag21 || any canJumpAgain_X || (flag22&&flag23) || downdash-cond) and
       (releaseJump || (autoJump && (vy==0 || sliding))) → 06fc start-jump block; else → 1eb6.
 06fc start block: (cart: pos.Y −= 0.001f); (sliding || vy==0) → justJumped = true; flag24 = wet && accFlipper (swimTime 30 if 0).
  pick extra jump only if !flag22 && !flag21, priority: Basilisk, WoFGoat, Santank, Unicorn, DownDash(cond), Sandstorm,
  Blizzard, Fart, Sail; each sets its local flag and clears its canJumpAgain_X; if none → canJumpAgain_Cloud = false
  (the default/fallthrough = cloud jump).  canRocket=false; rocketRelease=false; !onTrack → fullRotation=0;
  (vy==0 || sliding || (autoJump && justJumped)) → RefreshDoubleJumps(); isPerformingJump_DownDash = flag33.
  if (vy==0 || flag24 || sliding || flag21): vy = −jumpSpeed*gravDir; jump = jumpHeight; (stool); sliding → vx = (float)(3*−slideDir). → end
  elif downdash → vy = 16*gravDir. elif sandstorm: isPerformingJump_Sandstorm=true; sound 16; vy=−jumpSpeed*gravDir; jump=jumpHeight*3.
  elif blizzard: isPerformingJump_Blizzard; vy=−jumpSpeed*gravDir; jump=(int)(jumpHeight*1.5 DOUBLE).
  elif sail: jump=(int)(jumpHeight*1.25 double). elif fart: jump=jumpHeight*2. unicorn/goat/basilisk/santank (n/a).
  else (cloud, 1aa2): isPerformingJump_Cloud=true; sound 16; vy=−jumpSpeed*gravDir; jump=(int)(jumpHeight*0.75 double).
  Extra-jump visuals use Main.rand for dust/gore only.
 1eb6: releaseJump = false; ret.   not pressed (1ebe): jump=0; releaseJump=true; rocketRelease=true.

## WallslideMovement (100665696)
sliding=false; need slideDir≠0 && spikedBoots>0 && !mount && ((left && slideDir==−1) || (right && slideDir==1)).
x = pos.X (+width if slideDir==1) + slideDir (float); y = pos.Y+height+1 (gravDir<0: pos.Y−1); x/=16, y/=16;
wall = SolidTile((int)x,(int)y) && SolidTile((int)x,(int)y−1).
spikedBoots>=2: need wall; need (vy>0 && gravDir==1) || (vy<gravity && gravDir==−1); g = gravity (slowFall: /10 if
  TryingToHoverUp else /3, ×gravDir); fallStart=(int)(pos.Y/16); controlDown&&gravDir==1 (or controlUp&&−1) →
  vy=4*gravDir + dust; else vy = (−g + 1E-05f)*gravDir; sliding=true.
spikedBoots==1: need wall && ((vy > 0.5 (double) && gravDir==1) || (vy < −0.5 && gravDir==−1)); fallStart=(int)(pos.Y/16);
  controlDown → vy=4*gravDir else vy=0.5f*gravDir; sliding=true; dust (Main.rand).

## DashMovement (100665692)
prologue: (mount 62..65 → dashType=6); dashDelay==0 → dash = dashType; dash==0 → dashTime=0, dashDelay=0.
dash==2 && eocDash>0: NPC hit loop (no NPCs in fixtures → eocHit stays <0); eocHit>=0 branch: unless
  (left&&vx<0)||(right&&vx>0) → vx*=0.95f. dash 3 (solar) / 6 (mount): out of scope.
08cd: (mount CanDash/eocDash); dashDelay>0: eocDash>0 → eocDash−−; eocDash==0 → eocHit=−1; dashDelay−−; return.
dashDelay<0 (dashing): StopVanityActions; s1=12f, k1=0.992f, s2=max(accRunSpeed,maxRunSpeed), k2=0.96f, delay=20;
  per-dash dust (09a8..10ba, Main.rand); dash 2 sets k1=0.985f, k2=0.94f, delay=30; dash 4 s1=14f, k1=0.985f…
  134c (dash>0): door helper; vortexStealthActive=false; |vx|>s1 → vx*=k1, return; |vx|>s2 → vx*=k2, return;
  dashDelay=delay; vx<0 || (vx==0&&left) → vx=−s2, return; vx>0 || (vx==0&&right) → vx=s2; return.
dashDelay==0 (1453): dash>0 (mount CanDash): dash 1: DoCommonDashHandle(out dir, out go); go → vx = 16.9f*dir;
  tile probe (two points, ToTileCoordinates, SolidOrSlopedTile) → vx/=2; dashDelay=−1; dust. dash 2 (17fa): vx=14.5f*dir;
  same probe; dashDelay=−1; eocDash=15. (dash 3/4/5 at 19e4/1c0a/1e64.)
DoCommonDashHandle: dir=0, go=false; dashTime>0 → −−; <0 → ++; DashControl setting (local1 = DashControl==0);
  controlDash && !CCed && releaseDash → dir from direction / (right−left); right&&releaseRight&&local1 || dir==1:
  dashTime>0 || dir==1 → go,dir=1, dashTime=0, timeSinceLastDashStarted=0 else dashTime=15; left mirror with −15;
  go && controlDash → releaseDash=false.

## Update between HorizontalMovement (4b5e) and wings
… UpdateControlHolds (4d7c); sandStorm=false; JumpMovement (4d89); wingsLogic==0 → wingTime=0; rocketBoots==0 →
rocketTime=0; jump==0 → CancelAllJumpVisualEffects(false); DashMovement (4dc0); (mount 55 → WallClimb) else
WallslideMovement (4dea); CarpetMovement; DoubleJumpVisuals (4df6); wings (4dfb…).
First DashMovement call (436d) is inside a branch preceded by rocket resets + UpdateControlHolds → 69bf (another path).

## Update stat preparation
0031: maxFallSpeed=10; gravity=defaultGravity; jumpHeight=15 (static); jumpSpeed=5.01f; maxRunSpeed=originalRunSpeed;
runAcceleration=0.08f; runSlowdown=0.2f; accRunSpeed=maxRunSpeed; (no cart) onWrongGround=false; …; liquids/shimmer
(0d1..0240); vortexDebuff; maxFallSpeed += 0.01f.  092a gravity factor (OriginalPlayerFall.gravityFactor).
2d21: accRunSpeed*=0.3f, maxRunSpeed*=0.3f under some condition (TODO which).
3307: moveSpeed *= strongestMoveSpeedDebuff; runAcceleration *= moveSpeed; maxRunSpeed *= moveSpeed;
!oldStyleParkour → accRunSpeed *= strongestMoveSpeedDebuff. 335c UpdateJumpHeight.
46af: sandStorm → runAcceleration*=1.5f, maxRunSpeed*=2f; isPerformingJump_Blizzard&&hasJumpOption → runAcc*=3f, maxRun*=1.5f;
Fart → *3f, *1.75f; Unicorn/Santank/WoFGoat/Basilisk → *3f,*1.5f …
43c4: wings → WingAirLogicTweaks; empressBrooch runAcc*1.75f; hasMagiluminescence&&vy==0 → runAcc*1.75,max*1.15,acc*1.15,slow*1.75;
shadowArmor same; mount 43; sticky (0.25/0.25/2 + clamp vx) → 46af; powerrun; runningOnSand&&desertBoots ×1.75 all four → 46af;
slippy2 (runAcc*0.6, slowdown=0, iceSkate → runAcc*3.5, max*1.25); slippy (runAcc*0.7; iceSkate → *3.5, max*1.25 else slowdown*0.1) → 46af.

## SCOPE DECISION (draft)
Flat dry ground, no wings/rockets/mount/carpet/ice/sand/sticky/shimmer/liquids, no magiluminescence/shadow armor/brooch.
Accessories: Hermes-class running boots, Cloud/Blizzard/Sandstorm bottles + balloons, Shiny Red Balloon, Lucky Horseshoe,
Climbing Claws / Shoe Spikes (/Tiger Climbing Gear), Frog Leg, Tabi / EoC Shield (/Master Ninja Gear). Rocket-boot items
(Spectre/Lightning/Frostspark…) → OutOfScope (rocket flight) unless never jumping in air.
TODO read: upd 4800..4b5e, 4e00..(gravity/maxFall/slowFall)..8c80 dry path, 2d21 condition, fall section with noFallDmg,
runSoundDelay decrement 0a3e, releaseLeft/Right 71d0..71f8 & controls; ApplyEquipFunctional entries per item; then
harness (real ResetEffects/UpdateEquips/…/movement methods/DryCollision on flat world) + Lean + negatives.
4813: isPerformingJump_Sail&&hasJumpOption_Sail → runAcc*1.5f, maxRun*1.25f; carpetFrame≠−1 → runAcc*1.25f, maxRun*1.5f;
held 3106 && stealth<1 → maxRun reduced, accRunSpeed=maxRun; mount block (48d0..4b5d) → HorizontalMovement 4b5e.
4b63: forcedGravity / gravControl / gravControl2 (controlUp+releaseUp flips gravDir, fallStart, jump=0) else gravDir=1;
mount hover. (Gravitation potion flips are out of scope here: gravDir stays 1.)
674d (wings) / 67f8 (normal): cartRampTime<=0 → vy += gravity*gravDir; gravDir==1: vy>maxFallSpeed → vy=maxFallSpeed;
slowFall clamps (maxFall/3 unless hovering down; hovering up → maxFall/10) …; 69bf continues (collision 8394..).

## NEXT
1. Feasibility: run the REAL Player.Update(0) frame by frame (no patch) in a flat test world (dirt floor, optional
   walls for wall-slide) with the potion-buffs bootstrap; record position/velocity/jump/flags.
2. ApplyEquipFunctional entries for the in-scope items; compare with OriginalPlayerEquipment.supported.
3. Remaining Update pieces: 2d21 condition, runSoundDelay 0a3e, release flags 71d0, fall noFallDmg, control input path.

## BLOCKER (2026-11-20): real Player.Update not runnable unpatched in the private Mono
UpdateProbe.cs / capture_feas.py (feas-arm64-* kept): Player.Update(0) throws TypeInitializationException for
Terraria.Graphics.Capture.CaptureManager on frame 0 even with isControlledByFilm=true (which skips the only code
using it, IL_0bb0..1882) → Mono initialises the class when JIT-compiling Update. The cctor builds
CaptureCamera → new SpriteBatch(GraphicsDevice): null device → ArgumentNullException; uninitialised device →
AddResourceReference NRE; a working device needs FNA3D native (window/GL/Metal).
Options asked to Root: (a) drive the REAL sub-methods (ResetEffects, UpdateEquips, UpdateJumpHeight,
RefreshDoubleJumps, HorizontalMovement, JumpMovement, CancelAllJumpVisualEffects, DashMovement, WallslideMovement,
DoubleJumpVisuals, SlopeDownMovement, Collision.StepDown/StepUp, DryCollision, UpdateTouchingTiles,
SlopingCollision) in Update order, with the small inline Update segments (stat setup, gravity/clamp, release flags)
reproduced in the probe and disclosed; (b) a minimal private IL patch stubbing CaptureManager..cctor;
(c) a hidden SDL window to get a real GraphicsDevice.

## RESOLVED 2026-11-20: real Player.Update runs UNPATCHED (feas-arm64-1yuh1y4p)
Root chose (b) (minimal IL patch). Not needed: CaptureManager..ctor itself skips the GPU camera when Main.dedServ
(IL_0011), so the probe runs CaptureManager's cctor once under dedServ=true (RunClassConstructor) and restores
dedServ=false. Further bootstrap (all real game initialisers, no IL change): CreativePowerManager.Initialize,
ArmorSetBonuses.Initialize+BuildLookup, Main._achievements = new AchievementManager + AchievementInitializer.Load,
PlayerInput.Triggers.*.SetupKeys, world 200×600 with dirt floor rows 110..129, worldSurface 300, rockLayer 400,
left/top/right/bottomWorld, fallStart = player tile, player.isControlledByFilm = true (skips the local input block
IL_0bb0..1882: controls are set by the probe). 60-frame walk+jump trajectory runs without exceptions.
Root's cross-check requirement (sub-method chain vs full Update on sample frames) is still worth doing.

## ApplyEquipFunctional entries (movement fields only) — items not in OriginalPlayerEquipment.supported
399 Cloud in a Balloon: jumpBoost, hasJumpOption_Cloud. 983 Sandstorm in a Balloon: Sandstorm+jumpBoost.
1163 Blizzard in a Balloon: Blizzard+jumpBoost. 1164 Bundle of Balloons: Cloud+Sandstorm+Blizzard+jumpBoost.
1250/1251/1252 Horseshoe balloons (Cloud/Blizzard/Sandstorm): +jumpBoost+noFallDmg+hasLuck_LuckyHorseshoe.
5331: Cloud+Sandstorm+Blizzard+jumpBoost+noFallDmg+luck. 1724 Fart in a Jar: Fart. 1863 Fart balloon: Fart+jumpBoost.
3201 Tsunami in a Bottle: Sail. 3241 Sharkron Balloon: Sail+jumpBoost. 3250/3252: Fart/Sail+jumpBoost+noFallDmg+luck.
1249/3251 honey balloons (honeyCombItem side effects → out of scope). 3225 jumpBoost.
1579, 3200 running boots: accRunSpeed = 6f (as 54 Hermes). Rocket boots 128/405/898/1862/4874/5000/5077 → out of scope.
976 Tiger Climbing Gear: spikedBoots += 2. 977 Tabi: dashType = 1. 3097 EoC Shield: dashType = 2.
984 Master Ninja Gear: blackBelt, dashType = 1, spikedBoots = 2 (assignment, not +=).
Supported by the Equipment module already: 53, 54, 857, 987, 158, 159, 953, 975, 2423 (frog leg: autoJump,
jumpSpeedBoost += 1.6f, extraFall += 10), 285/212 moveSpeed.
Fall damage → Player.Hurt → CombatText.NewText needs FontAssets.CombatText: reuse ../original-healing-potions/fonts.json
(cloned here, same sha) and its Fonts() construction (real ReLogic DynamicSpriteFont + FontPage from extracted data).

## Lean frame plan (in Update order)
fall step (188d, prev state; OriginalPlayerFall.step) → stat setup 0031 (+gravity factor 092a) → ResetEffects +
UpdateEquips (OriginalPlayerEquipment.update + own entries for unsupported items) → 3307 moveSpeed scaling →
UpdateJumpHeight → 34d0 double-jump refresh/clear → 46af.. double-jump run boosts (sandStorm, Blizzard, Fart, Sail)
→ gravDir=1 → HorizontalMovement (OriginalPlayerMovement.horizontalMovement; matches non-wing path) → sandStorm=false →
JumpMovement (own, with extra jumps) → jump==0 → CancelAllJumpVisualEffects(false) → DashMovement (own) →
WallslideMovement (own) → DoubleJumpVisuals sandStorm flag → gravity add + clamp → release flags 71d0 →
collision (OriginalPlayerMovement.finishOnFoot / Body.*).
TrajProbe.cs + capture_traj.py: first corpus traj-arm64-* (6 cases, 1325 frames, no exceptions).

## Lean module v1 (Lean4Terria/OriginalAccessoryMovement.lean) — build-r4 + ReplayTraj: first corpus 1325/1325 frames
Finding: released OriginalPlayerMovement.State.finishOnFootWith clamps velocity to ±16 unconditionally; in the CIL
that clamp (IL_8323..8367) sits inside the wet mount-49 jump branch (IL_82ba). A Tabi dash (16.9f) exposed it. The
module therefore has its own `finish` built from the released Body operations (report to Root).

## 2026-11-20 later
- PlayerFrame IL_1da9..1ddd: sandStorm && miscCounter%4==0 && itemAnimation==0 → ChangeDir(−direction);
  UpdateMiscCounter (Update IL_0672) +1, wrap at 300. Added (miscCounter recorded by the probe from now on).
- BordersMovement (Update IL_8e19): x clamped to [leftWorld+640, rightWorld−640−width] with vx=0; top border. Added.
- ResizeHitbox (Update IL_037e and ResetEffects IL_0e73): y := (y+h)−42 float round trip. Added (once; twice is the
  same).
- OPEN: with the head in [2^k−h, 2^k) the original sometimes applies one more round trip after the collision.
  MicroProbe.cs / capture_micro.py (micro-arm64-*): sub-method chain (ResizeHitbox, ResetEffects, gravity,
  SlopeDownMovement, DryCollision, UpdateTouchingTiles, SlopingCollision, FloorVisuals, BordersMovement,
  ItemCheckWrapped, PlayerFrame, UpdateMiscCounter) reproduces "pre round trip, no post" except rows where the
  previous frame's start was ≥ ~1024.5; only three methods call ResizeHitbox (Update, ResetEffects,
  UpdatePortableStoolUsage). Not resolved → explicit OutOfScope `straddlesBinade` in `frame`.
- worldSurface 300 made the whole platform region "space" (gravity factor < 0.8 resets fallStart every frame → no
  fall damage ever). New corpora use worldSurface 100 (recorded in H env).
