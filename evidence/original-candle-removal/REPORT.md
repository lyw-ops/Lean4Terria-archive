# Candle dust29 production extension — RELEASED

The only production change in this delivery is `Lean4Terria/OriginalHeldItemLight.lean`.
All existing signatures and structures are preserved. `handlesDust` now owns29;
`advance` uses its real blue-light branch; `dustAlpha` uses its softened RGB
opacity and ordinary alpha subtraction.242 and the former held-light branches
retain their calculations. No Session/Desktop/Bank/Chest file was edited.
The initial independent removal audit is preserved in REPORT.audit-baseline.md.

## Native continuous evidence

`removal-exmr8_4v/native.json` records desktop Terraria1.4.5.8 from a physical
private executable.24 independent scenarios cross tiles49/372/646, fail3/break10,
ordinary/noGravity, and two viewport-bottom positions. Each starts from its
explicit seed, empty dust pool and declared tile/viewport inputs, calls actual
KillTile(effectOnly=true,noItem=true), then runs160 consecutive actual UpdateDust.
For noGravity cases, setting the newly born particles' noGravity=true is an
explicit additional initial input after creation. No native state is fed back
into the Lean transition or production code.

The privately compiled and linked production module passed LifecycleReplay:
156 allocations,3840 UpdateDust calls,4283 live particle observations,4439 light
calls,196 GetAlpha matrix cases. It compares all56 RNG cells and cursor before
and after every step, live slots/types/alpha/gravity/noLight, position/velocity/
scale/rotation Float32 bits and atlas frame; seven declared light colours through
actual GetAlpha; actual GetVisualScale/Rotation. Inactive particles remain absent
for the rest of the trajectory. All24 cases finish with no live particles.
The matrix independently crosses types29/242,14 alpha values from−255 to1021,
and seven RGBA light inputs including transparent and low-alpha colours.

Recording hooks enter both native Lighting.AddLight(int,int,float,float,float)
and its torch-style overload, leaving the original bodies intact. The latter
records actual TorchID.TorchColor output. Thus the29 blue branch and242 torch15
branch are compared against actual native light calls, including the dying tick.
This is method-call equivalence, not a claim about propagated world lighting.

## Regression and negative controls

The private native-linked HeldRegression reran the original31 held-light scenarios:
44587 ItemCheck_EmitHeldItemLight calls,2387 dust creations,267604 live particle
observations,41823 held lights,28177 UpdateDust,64740 dust lights,42175 itemLocation
checks and24633 shared advanceDust cross-checks. Complete RNG tables/cursors match
after every original call. See held-regression.log and its build/source manifest.
This reran the old positive suite; its historical31 negative controls were not
rerun or relabelled as new tests.

The old48-case creation contract also reran using the patched production source:
312 NewDust calls,87 allocations and39 one-step observations. This preserves the
mixed/full/pressure/sentinel contract described in INTERFACE.md. See creation-current.log.

All nine new mutations successfully elaborate, compile to C, and link before
runtime assertion rejection: missing29 dispatch, orange fallback, blue cap0.6,
wrong green factor, gravity0.1, alpha25 shortcut, unsoftened RGB opacity, missing
alpha subtraction and missing RGB clamp. mutation29-results.json and per-case
build/runtime logs are the receipts. A compilation failure is a harness failure,
never a detected mutant. The old audit's11 controls remain historical evidence.

## Owning CIL and drawing boundary

Dust.UpdateDust IL_169f..16f4: use old scale×1.4 capped at1 and updated particle
tile, RGB=(0.1v,0.4v,v).29 shares flame gravity+0.05 and common damping/shrink.
Dust.GetAlpha IL_0c95..0ca2 changes RGB opacity from(255−alpha)/255 to
(opacity+3)/4; generic tail IL_0d94 truncates/clamps RGB and clamps light.A−alpha.
The242 alpha25 branch remains separate. Alpha0/white29 isRGBA0xffffffff;
242 isRGBA0xffffff19 (native Color.PackedValue0x19ffffff).

Main.DrawDust was read and saved, not executed as a drawing or GUI acceptance test.
The ordinary29/242 sprite uses position−screenPosition (no+4), frame, origin(4,4),
GetVisualRotation and GetVisualScale, SpriteEffects.None and premultiplied AlphaBlend.
The+4 appears only in Lighting.GetColor tile sampling: truncate(double(position)+4)
then integer divide16.29/242 do not force white (that override is6,15,59..64).
Their default color=0 skips the second GetColor overlay. The culling rectangle
and black-colour deactivation remain caller work, detailed in INTERFACE.md.

## Scope, integrity, reproduction

The ordinary zero-fadeIn/no-customData/non-fullBright/child-safety-disabled particle
branch is covered. Shader/custom-colour overlay behavior, actual DrawDust calls,
full PickTile/removal/drop/Session integration, sound, dust45 and packaged GUI
acceptance are outside this patch. Parent owns those integrations. No claim of
full candle gameplay completion is made here.

Original Terraria.exe hash d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0;
original executable/server/FNA before/after guards match in input-integrity.json.
Runs write only to private directories, use a private save path and block real
save access. No GUI, API key, network mutation or Git action was used.
The first lifecycle compile hit a C# local-name collision and was corrected;
the first successful continuous capture recorded only the RGB AddLight overload,
so242 light coverage failed visibly. The final capture adds the torch overload
and passes; earlier runs are not substituted for the final evidence.

Reproduce the final checks from repository root:

```sh
python3 .lake/original-candle-removal/capture.py lifecycle
python3 - <<'PYBUILD'
import sys
sys.path.insert(0,'.lake/original-candle-removal')
import build_held_regression as b
ok,path=b.build(b.HERE/'lifecycle-build',replay='LifecycleReplay')
assert ok,path
print(path)
PYBUILD
.lake/original-candle-removal/lifecycle-build/lifecyclereplay .lake/original-candle-removal/removal-exmr8_4v/native.json
python3 .lake/original-candle-removal/mutations29.py .lake/original-candle-removal/removal-exmr8_4v/native.json
python3 .lake/original-candle-removal/build_held_regression.py
.lake/original-candle-removal/held-regression/heldregression .lake/original-held-item-light/held-lbbau2e3
bash .lake/original-candle-removal/replay-current.sh
```

production-source-sha256.json and production-evidence-sha256.json bind this release.
The production source and this private directory are released to parent integration;
no shared joint build was run by this agent.
