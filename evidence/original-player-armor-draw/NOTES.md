# OriginalPlayerArmorDraw — Claude working notes (private, WIP)

Task (Root 2026-11-19): NEW Lean4Terria/OriginalPlayerArmorDraw.lean (+ same-name dir), private .lake/original-player-armor-draw/.
Methods (desktop exe d52c7ea7…): PlayerDrawSet.BoringSetup 100678349 (7669 IL lines), PlayerDrawLayers.DrawPlayer_13_Leggings
100678391 (983), DrawPlayer_17_Torso 100678399 (856), DrawPlayer_17_TorsoComposite 100678400 (407), DrawPlayer_21_Head
100678405 (3466). Ordinary unmounted branch. Dep: released OriginalPlayerEquipment (formal 87c5de85…, Model f12712ba…,
Tables 484225e7…). Pose, texture sizes and sampled colours = typed inputs. Close: bare + armored, both facings, idle+moving
frames, ordered DrawData vs private Mono (src rect, offset, flip, tint, armor/vanity selection); negatives detected.
Harness: copied safeio.py/DumpBits.cs/dump.py from ../original-tile-light-sources/claude (TOOL path fixed). Dumps: dump-qmt401re/il.
Build recipe: ../original-tile-light-sources/claude/build.py (Root private_build.py cannot link: no -L toolchain/lib).
Mono capture recipe: ../original-tile-light-sources/claude/capture_sources.py (+SourcesProbe.cs patterns).

## Leggings (DrawPlayer_13_Leggings) ordinary path (not sitting, legs != 140, != 169)
if legs==169 return. [sitting branch: DrawSittingLegs … OUT OF SCOPE]. legs==140 special (Extra[73]) OUT OF SCOPE.
if 0<legs<ArmorIDs.Legs.Count && (!ShouldOverrideLegs_CheckShoes(d) || wearsRobe):
  if invis return
  pos = legsOffset(V_1) + new Vector2((int)(Position.X - screen.X - legFrame.Width/2 + width/2) [ints: legFrame.Width/2 int div,
        conv.r4; width/2 int div conv.r4; float sub/add then conv.i4 conv.r4], (int)(Position.Y - screen.Y + height - legFrame.Height + 4))
        + legPosition + legVect
  DrawData(ArmorLeg[legs], pos, legFrame, colorArmorLegs, legRotation, legVect, 1, playerEffect, 0){shader=cLegs}
  if legs==60: same with Extra[278], shader 0
  if legsGlowMask != -1: (274: two jittered copies with Main.rand.Next(-10,10)*0.125 OUT OF SCOPE) else GlowMask[legsGlowMask], legsGlowColor, shader cLegs
else (bare): if invis or ShouldOverrideLegs_CheckShoes return
  pos = new Vector2(same ints) + legPosition + legVect   (NO legsOffset!)
  Players[skinVar,11] colorPants (shader 0 default), then Players[skinVar,12] colorShoes
Order of Vector2 additions: (legsOffset + V) + legPosition + legVect.

## BoringSetup (read so far to IL_1a70)
- cHead/cBody/cLegs from player; wearsRobe => cLegs = cBody. isSitting from sitting helper; mounts 17/23/45 => sitting.
- Position = drawPosition + (MountXOffset*direction, 0); sitting/sleeping adjust (OUT OF SCOPE: require !isSitting,!isSleeping).
- missingHand = body in long list (IL_04d0..0a2f; extract as table); missingArm = body != 83.
- GetHairSettings(...), hairDyePacked, skinDyePacked; mount adjustments (OUT OF SCOPE).
- mountOffSet = HeightOffsetVisual; Position.Y -= mountOffSet.
- playerEffect=0 itemEffect=1 (later flipped by direction presumably).
- colorHair = GetImmuneAlpha(GetHairColor(true), shadow); many colours from Lighting.GetColorClamped(
   (int)((double)Position.X + width*0.5)/16, (int)(...Y ... )/16, <player colour>) — 14 calls IL_0c7b..126a. (sampled colour inputs)
- colorMount = colorArmorBody; colorElectricity = (255,255,255,100); colorDisplayDollSkin = colorBodySkin.
- glow masks: head/body/arm/legs glowMask=-1, colours Transparent; then huge per-id chains (head 169..292, body 175,208,227,…).
  ordinary armor => all -1 (verify per tested ids).

## BoringSetup colours (IL_0c7b..1294), tileX = (int)((double)Pos.X + width*0.5)/16 (int div)
 eyeWhites  = ImmuneAlpha(GetColorClamped(tx, (int)(((double)Pos.Y+h*0.25)/16.0), White))
 eyes       = ImmuneAlpha(GCC(tx, ty(0.25 dbl), eyeColor)); head = ImmuneAlpha(GCC(.., 0.25 dbl, skinColor))
 bodySkin   = ImmuneAlpha(GCC(0.5 dbl, skin)); legs = ImmuneAlpha(GCC(0.75 dbl, skin))
 shirt=ImmuneAlphaPure(GCC(0.5 dbl, shirtColor)); underShirt=Pure(0.5 dbl, underShirtColor); pants=Pure(0.75 dbl, pants); shoes=Pure(0.75 dbl, shoe)
 armorHead = Pure(GCC(tx, (int)((double)Y+h*0.25)/16 [INT div], White)); armorBody 0.5 int; colorMount=armorBody; armorLegs 0.75 int; floatingTube 0.75 int
 colorHair = ImmuneAlpha(GetHairColor(true), shadow) earlier (IL_0c58).
 Then glowmasks (per id), GetImmuneAlphaPure on glow colours; Load* textures; hatRack/displayDoll (scope: false);
 special head/body/legs combos (head 78/79/80/283 + body 51 + legs 47; body 194+legs 134) modify colorArmor* (out of scope ids);
 buff effects (honey..witheredWeapon) => multipliers; only if !=1 -> buffColor; ordinary: all flags false.
 socialGhost / socialIgnoreLight / opacityForAnimation!=1 / held 3106 / shroomiteStealth / setVortex / hideEntirePlayer* => out of scope.
 gravDir==1: dir==1 -> playerEffect 0 else 1; !dead -> legPosition.Y=headPosition.Y=bodyPosition.Y=0 (MUTATES PLAYER). gravDir!=1: 2/3, Y=6.
 legVect=(legFrame.W*0.5f, legFrame.H*0.75f); bodyVect=(W*0.5, H*0.5); headVect=(W*0.5, H*0.4)  (all from legFrame!)
 merman/forceMerman => out of scope; else !dead -> headRotation=0.
 hairFrontFrame/hairBackFrame from bodyFrame (H-=2, Y-=336?...), hidesTopSkin body in {82,83,93,21,22}; hidesBottomSkin body 93 or legs in {20,21,216,214,215}
 hairOffset=GetHairDrawOffset(hair,hatHair); helmetOffset=GetHelmetDrawOffset(false); legsOffset=GetLegsDrawOffset(); CreateCompositeData().

## Torso (non-composite; only if !usesCompositeTorso)
P0(adj) = new Vector2((int)(Pos.X-scr.X - bodyFrame.W/2 + width/2) + adj [int add], (int)(Pos.Y-scr.Y + height - bodyFrame.H + 4))
 pos = P0 + bodyPosition + new Vector2(bodyFrame.W/2 (int div, conv.r4), bodyFrame.H/2)
if 0<body<Count: src=bodyFrame{X+=armorAdjust, W-=armorAdjust}; adj=armorAdjust unless direction==-1 -> 0
  if invis && body in {21,22}: skip to hand; else tex = Male? ArmorBody[body] : FemaleBody[body]; colorArmorBody, bodyRotation, bodyVect, 1, playerEffect, 0; shader cBody
  if bodyGlowMask!=-1: GlowMask[...] bodyGlowColor shader cBody (same pos/src)
  hand: if missingHand && !invis: Players[skinVar,5] at P0(0)+..., src bodyFrame, colorBodySkin, shader skinDyePacked. return
else: if invis return; (female and male identical in IL!) Players[skin,4] colorUnderShirt; Players[skin,6] colorShirt; Players[skin,5] colorBodySkin shader skinDyePacked; src bodyFrame, adj 0.

## TorsoComposite (usesCompositeTorso)
V0 = P0(0) + bodyPosition + (bodyFrame.W/2, bodyFrame.H/2)   [P0 as torso]
V1 = Main.OffsetsPlayerHeadgear[bodyFrame.Y / bodyFrame.H]; V1.Y -= 2
V0 = V0 + V1 * (float)(-ToDirectionInt((playerEffect & 2) != 0))   (ToDirectionInt(b)= b?1:-1)
(GetCompositeOffset_BackArm computed, result discarded: (6*(eff&1?-1:1), 2*(eff&2?-1:1)))
if 0<body<Count: drawn=true; if !invis || IsArmorDrawnWhenInvisible(body) [= (body-21)>1u i.e. body not 21/22]:
   DrawCompositeArmorPiece(ctx=2, DD(ArmorBodyComposite[body], V0, compTorsoFrame, colorArmorBody, bodyRotation, bodyVect, 1, playerEffect, 0){shader cBody}, body)
   if body==71: same with Extra[277], shader 0
if !drawn && !invis: Players[skin,4] compBackShoulderFrame colorUnderShirt; Players[skin,6] compBackShoulderFrame colorShirt;
                     Players[skin,4] compTorsoFrame colorUnderShirt; Players[skin,6] compTorsoFrame colorShirt  (shader default 0)
coat: 0<coat<Count && (!invis||drawnInvis(coat)): DrawCompositeArmorPiece(2, ArmorBodyComposite[coat], V0, compTorsoFrame, colorArmorBody,.., shader cCoat, coat)
drawFloatingTube: Extra[105] Rect(0,56,40,56) floatingTubeColor shader cFloatingTube (scope: off)
DrawCompositeArmorPiece(ctx, dd, piece): add dd; if hideEntirePlayer||hideExceptHelmets return;
  ctx 0,1,3,4 -> if armGlowColor.Packed>0: dd' color armGlow, src.Y+=224 (piece 227: 2 jittered Main.rand OUT) add
  ctx 2 -> same with bodyGlowColor
  ctx4&head269 / ctx3&piece205 / piece 251 / piece 259 -> special (OUT OF SCOPE ids)

## CreateCompositeData (only fields used here)
usesCompositeTorso = (0<body<BodyCount) ? Body.Sets.UsesNewFramingCode[body] : false; if body<1 -> true. If !composite return.
frame = bodyFrame.Y / bodyFrame.H; torsoPoint=(0,0) except frame==5 -> X=1. compTorsoFrame = Rect(X*40, (0+2)*56, 40, 56)
compBackShoulderFrame = Rect(1*40, (1+2)*56, 40, 56) = (40,168,40,56). (arm frames/shoulder offsets: other layers, not here)

## Head (DrawPlayer_21_Head) ordinary
V1 = Zero; player.ApplyHeadOffsetFromMount(ref V1)  [no mount: check]; V2 = helmetOffset + V1
DrawPlayer_21_Head_TheFace(d)  (846 lines; face skin/eyes)
V3 = head in {14,56,114,158,69,180}; V4 = head==28; V5 = head in {39,38}; V6 = true (mount 54/PlayerIsHidden -> false; scope no mount)
hair pos V8 = Floor(Position - screenPosition + V7) + headPosition + headVect + V1,
   V7 = ((float)(-bodyFrame.W/2 + width/2) [int arith], (float)(height - bodyFrame.H + 4)); if (playerEffect&2) V8.Y += bodyFrame.H - hairFrontFrame.H; V8 += hairOffset
faceMask (scope: faceMask<=0) ...
HP(src) = V2 + new Vector2((int)(Pos.X-scr.X - bodyFrame.W/2 + width/2), (int)(Pos.Y-scr.Y + height - bodyFrame.H + 4)) + headPosition + headVect
if V6 && fullHair: col=colorArmorHead, sh=cHead; if UseSkinColor[head]: col = displayDoll? dollSkin : colorHead; sh = skinDyePacked
   DD(ArmorHead[head], HP, bodyFrame, col, headRotation, headVect, 1, playerEffect, 0){sh}; if !invis: DD(PlayerHair[hair], V8, hairFrontFrame, colorHair, headRot, headVect,..){hairDyePacked}
if V6 && hatHair && !invis: DD(PlayerHairAlt[hair], V8, hairFrontFrame, colorHair, ...){hairDyePacked}
chain: head 270 / 282 / (V6&&V3) / 259 (OUT OF SCOPE ids) /
 else if V6 && 0<head<Count && !V4: if invis && V5 -> skip; head 13 / 265 (OUT) else GENERIC:
   src = bodyFrame; hv = headVect; if gravDir==1: src.H -= 4 else { hv.Y -= 4; src.H -= 4 }
   col=colorArmorHead, sh=cHead; if UseSkinColor[head]: col = displayDoll? dollSkin : colorHead; sh=skinDyePacked
   tex = ArmorHead[head] (mount 288 special OUT); DD(tex, V2 + P0head + headPosition + headVect(FIELD, not hv), src, col, headRotation, hv, 1, playerEffect, 0){sh}
   head 292 / 109 extras (OUT); if headGlowMask != -1: (309/273 special) else GlowMask[headGlowMask] same pos/src with headGlowColor, origin hv, sh cHead
   head 211 extra (OUT)
 else if V6 && !invis && !(face>=0 && Face.Sets.PreventHairDraw[face]): DD(PlayerHair[hair], V8, hairFrontFrame, colorHair, headRotation, headVect, 1, playerEffect,0){hairDyePacked}
after: beard (scope beard<=0), head 205/214/137 extras, babyBird (OUT).

## Armor/vanity selection = Player.PlayerFrame IL_0026..0234 (token 100665864)
head = GetEffectiveArmor(10).headSlot >= 0 ? GetEffectiveArmor(10).headSlot : GetEffectiveArmor(0).headSlot  (body 11/1 bodySlot, legs 12/2 legSlot)
!dead -> UpdateVisibleAccessories (accessories; OOS); wearsRobe=false; SetMatch(req{head,body,legs,Male,slot=1}, ref wearsRobe) -> legs if != -1;
 SetMatch(slot 2, ref V0 dummy) -> legs; SetMatch(slot 0) -> head. body 93 -> shield=handoff=0; DisableHandOnAndOffAccDraw...; capes (OOS accessories)
 legs 67/140 -> shoe=0; werewolf/merman OOS; face OverrideHelmet (face<=0 scope).
GetEffectiveArmor(slot): if armor[slot].IsAir: for i in 0..Loadouts.Length-1: it=Loadouts[i].Armor[slot]; if !it.IsAir && it.favorited: if CanShareArmor(it, slot) return it (out loadout i) else break->armor[slot]... (see IL)
Male = PlayerVariantID.Sets.Male[skinVariant]
hairDyePacked = hairDye + 1000 (PackShader(x,1)); head==0 && hairDye==0 -> 1001.
hairFrame: r=bodyFrame; r.H-=2; r.Y-=336; if r.Y<0 r.Y=0; front=back=r; hideHair -> H=0 both; else backHairDraw -> front.H=26
backHairDraw = hair>50 && !(56..63) && !(74..77) && !(88..89) && hair not in {94,100,104,112} && hair<116; then hair in {133,134,146,162,6} -> true
SetMatch (100665874): slot0: head==201 -> (mount54?201: male?201:202). slot1 (body; V4=true): 15→88 36→89 41→97 42→90 58..63→91..96 77→121
 165→male?118:99 166→(V4=false) male?119:100 167→male?101:102 180→115 181→116 183→male?136:123 191→131 93→165 90→166 88→168
 81→ (Legs==-1||Legs==0)?169:-1  213→187 215→189 219→196 221→199 223→204 231→214 232→215 233→216 241→229 256→244; result!=-1 -> wearsRobe=V4
 slot2 (legs): 57 male→137; 83 male→117; 84 male→120; 132 male→135; 180 !male→179; 184 !male→183; 146→male?146:147; 154→male?155:154;
 158 male→157; 191 !male→192; 193 !male→194; 197 !male→198; 203 !male→202; 208 !male→207; 219 !male→220; 232 !male→233; 236 !male→248; 249 !male→250
CanShareArmor(item, armor slot) = CanEquipInArmorSlot (slot%10 in 0..2 → head/body/legSlot>=0; then DualEquipArmor[type] || !HasSameItemInSlot(item, (vanity? VanityArmorSlots : ArmorSlots)(Main.LocalPlayer)))

## CHECKPOINT 2026-11-19 (paused: disk full)
- Lean: Lean4Terria/OriginalPlayerArmorDraw.lean + /Basic.lean + /Tables.lean (generated by gen_tables.py) compile privately (build-r1, build.py).
- Probe ArmorProbe.cs + capture_armor.py: shipped Mono arm64 runs; bare cases capture end-to-end (mono-arm64-z0m77ldf? see ls, 4 cases ok,
  11 commands each). Fixed: ReLogic resolve order, SavePath before TextureAssets, Players[,] alloc 12x16, SetDefaults optional params.
- Last attempt mono-arm64-63zk7j6d FAILED with ENOSPC (disk 100% full: 123 MiB free; .lake = 267 GiB). Nothing deleted.
- Next: rerun capture (armor/vanity/loadout cases), write ReplayArmor.lean driver, compare, negatives, release.
