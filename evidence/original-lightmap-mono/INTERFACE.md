# OriginalLightMap — interface supplement (shipped Mono gate)

No API change. The interface is exactly `../original-lightmap/INTERFACE.md` for the formal source
`Lean4Terria/OriginalLightMap.lean` sha256
`17aeaf5a68892616e5e197ecdb34de5294ed4a3634bf31d1551c81c949a123a0` (unchanged, still not
integrated; formal `lightAt` is still the depth approximation).

Only one statement of the release changes:

* Runtime: the release's “Mono-sensitive water expression” caveat is closed. The real
  `LightMap.Blur` (and the rest of the map/FastRandom suite) inside the shipped macOS Mono
  6.13.0 (main/bac5187f), both the arm64 slice the game runs on Apple Silicon and the x86_64 slice
  under Rosetta, produces the same bits as the module, i.e. Single rounding after each of the two
  water multiplications (`acc * f32(water.c * r)`). Main may treat every `Float32` operation of the
  module as the shipped runtime's arithmetic. A double-intermediate implementation is wrong for
  the shipped game (rejected on the native corpora).

Still runtime-dependent (unchanged from the release, not exercised by LightMap values): NaN /
out-of-range float→int conversions in the `Lighting.GetColor` helpers
(`.runtimeDependentConversion`). `LightingEngine` scenarios (UpdateLightDecay, per-frame lights,
Present, GetColor) were compared on .NET 8 only; their floats are single operations on Singles.

Pending exactly as before: TileLightScanner sources/masks, AddLight callers, frame cadence/area,
other light modes, renderers.
