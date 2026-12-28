/-! Example leaf (leafkit demo): `Terraria.Utils.Clamp<int>`, `Utils.Clamp<float>` and
`Utils.GetLerpValue(float, float, float, bool)` of Terraria 1.4.5.8, transcribed from the IL in `il/`. -/
namespace LeafkitExample.Utils

/-- `System.Single.CompareTo(float)` (Mono corlib): ordered compare, then NaN sorts below every number,
NaN = NaN, and -0 = +0. -/
def compareSingle (a b : Float32) : Int :=
  if a < b then -1
  else if b < a then 1
  else if a == b then 0
  else if a.isNaN then (if b.isNaN then 0 else -1)
  else 1

/-- `Utils.Clamp<int>`: IL_0000..IL_0012 test `value.CompareTo(max) > 0` first, then `value.CompareTo(min) < 0`. -/
def clampInt (value min max : Int32) : Int32 :=
  if value > max then max
  else if value < min then min
  else value

/-- `Utils.Clamp<float>`: same IL through `Single.CompareTo`. -/
def clampSingle (value min max : Float32) : Float32 :=
  if compareSingle value max > 0 then max
  else if compareSingle value min < 0 then min
  else value

/-- `Utils.GetLerpValue(float from, float to, float t, bool clamped)` (from/to renamed start/stop). The IL branches are `bge.un`/`ble.un`
(taken when unordered), so every early return needs an ordered comparison. -/
def getLerpValue (start stop t : Float32) (clamped : Bool) : Float32 :=
  if clamped && start < stop && t < start then 0
  else if clamped && start < stop && stop < t then 1
  else if clamped && !(start < stop) && t < stop then 1
  else if clamped && !(start < stop) && start < t then 0
  else ((t - start).toFloat / (stop - start).toFloat).toFloat32

end LeafkitExample.Utils
