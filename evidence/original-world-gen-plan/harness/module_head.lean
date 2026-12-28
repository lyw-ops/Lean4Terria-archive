/-!
# World-generation plan of desktop Terraria 1.4.5.8 (`Terraria.exe` sha256 `d52c7ea7…03e0`)

Hand transcription of the real desktop CIL (dumps in `.lake/original-world-gen-plan/harness/
dumpsel-*/il/`) of the pass registry and the pass driver; the terrain passes themselves are NOT
here (each is a typed callee, listed in `INTERFACE.md` with its weight and native method):

* `WorldGen.AddPasses` 100667780 — exact registration order, the `skyblockWorldGen`,
  `Skyblock.denyAllGeneration` (= `WorldGen.skyblockWorldGen`, 100679672) and
  `SecretSeed.dualDungeons.Enabled` branches; `WorldGen.AddGenerationPass` (three overloads,
  100667754/5/6); `WorldGenerator.Append` 100669499; `PassLegacy..ctor` (both) with
  `PassLegacy.GetWeight` 100677014 (`_weightMap`, `Single` widened to `double`, default `1f`);
  `TerrainPass` / `JunglePass` / `DitherSnakePass` constructors (weights `449.3721923828125`,
  `10154.65234375`, `1`); `GenPass..ctor` (enabled), `Disable`; `WorldGen.DisablePassesForSpecialSeeds`
  100667781 (the 12 passes the dual-dungeons seed disables).
* `WorldGenerator.GenerateWorld` 100669500 (total weight over enabled passes, abort / pause loop,
  resumption from `WorldGen.Manifest.GenPassResults.Count`, return `!aborted`) and
  `WorldGenerator.RunPass` 100669502 (skip result for a disabled pass; otherwise
  `Main.rand = new UnifiedRandom(_seed)`, `progress.Start(weight)`, `GetPassConfiguration`,
  `Apply` with exceptions reported and swallowed, `progress.End()`, the liquid invariant, and
  `RandNext = WorldGen.genRand.Next()` — `genRand` IS `Main.rand` (100667643)).
* `GenerationProgress` `.ctor`, `Start`, `End`, `set_Value` (`Utils.Clamp<double>`), `Set` (both),
  `TotalProgress`.
* `Terraria.Utilities.UnifiedRandom` `.ctor(int)` / `SetSeed` 100669664 / `InternalSample`
  100669666 / `Next()` / `Next(int)` / `Next(int, int)` / `Sample` (single-index Knuth variant:
  `inext`, `inext + 21` wrapped at 55) — a small direct dependency transcribed here.

The constant tables (`genPassNameIds`, `legacyWeightMap`, `addPassesLegacy`) are generated
mechanically from the `.cctor` / `AddPasses` CIL by `harness/gen_tables.py` and natively checked.
The `WorldGenerator.Controller` (debug snapshots, world hashing, pausing) and every pass body are
typed callees (`Callees m`); nothing defaults to "pass succeeded".
-/
namespace Lean4Terria.OriginalWorldGenPlan

inductive Fault where
  /-- `ArgumentOutOfRangeException` of `UnifiedRandom.Next(max)` / `Next(min, max)`. -/
  | argumentOutOfRange (detail : String)
  /-- `conv.i4` of an out-of-range `double` (runtime-dependent). -/
  | runtimeDependentConversion (value : Float)
  /-- A name the `GenPassNameID` table does not have (the CIL cannot produce it). -/
  | unknownNameId (field : String)
  /-- An exception raised by a callee that the native code does not catch. -/
  | callee (name : String) (detail : String)
deriving Repr, Inhabited

/-! ## `Terraria.Utilities.UnifiedRandom` -/

structure UnifiedRandom where
  seedArray : Array Int32
  inext : UInt32
deriving Inhabited, Repr, BEq

namespace UnifiedRandom
def mbig : Int32 := 2147483647
def mseed : Int32 := 161803398

/-- `.ctor(int)` → `SetSeed(seed)`. -/
def create (seed : Int32) : UnifiedRandom := Id.run do
  let mut a := Array.replicate 56 (0 : Int32)
  let num4 : Int32 := if seed == -2147483648 then mbig else if seed < 0 then -seed else seed
  let mut num2 := mseed - num4
  a := a.set! 55 num2
  let mut num3 : Int32 := 1
  for i in [1:55] do
    let idx := (21 * i) % 55
    a := a.set! idx num3
    num3 := num2 - num3
    if num3 < 0 then num3 := num3 + mbig
    num2 := a[idx]!
  for _ in [1:5] do
    for k in [1:56] do
      let v := a[k]! - a[1 + (k + 30) % 55]!
      a := a.set! k (if v < 0 then v + mbig else v)
  return ⟨a, 0⟩

/-- `InternalSample()`. -/
def internalSample (r : UnifiedRandom) : Int32 × UnifiedRandom :=
  let i := if r.inext + 1 > 55 then 1 else r.inext + 1
  let j := if i + 21 > 55 then i + 21 - 55 else i + 21
  let n := r.seedArray[i.toNat]! - r.seedArray[j.toNat]!
  let n := if n == mbig then n - 1 else n
  let n := n + ((n >>> 31) &&& mbig)
  (n, ⟨r.seedArray.set! i.toNat n, i⟩)

/-- `Next()`. -/
def next (r : UnifiedRandom) : Int32 × UnifiedRandom := r.internalSample

/-- `Sample()`. -/
def sample (r : UnifiedRandom) : Float × UnifiedRandom :=
  let (n, r) := r.internalSample
  (Float.ofInt n.toInt * 4.656612875245797e-10, r)

/-- `conv.i4` of a `double` in range (truncation); out of range is runtime-dependent. -/
def convI4 (v : Float) : Except Fault Int32 :=
  if v.isNaN || v ≤ -2147483649 || v ≥ 2147483648 then .error (.runtimeDependentConversion v)
  else .ok (Int32.ofInt (if v < 0 then -((-v).floor.toUInt64.toNat : Int) else (v.floor.toUInt64.toNat : Int)))

/-- `Next(maxValue)`. -/
def nextMax (r : UnifiedRandom) (maxValue : Int32) : Except Fault (Int32 × UnifiedRandom) := do
  if maxValue < 0 then throw (.argumentOutOfRange "maxValue")
  let (s, r) := r.sample
  return (← convI4 (s * Float.ofInt maxValue.toInt), r)
end UnifiedRandom

/-! ## Tables generated from the CIL (`harness/gen_tables.py`) -/

