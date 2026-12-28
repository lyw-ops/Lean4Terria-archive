# WIP-CHECKPOINT — arm64 native capture for stages 1–2 (written 2026-11-20 23:25 by the leaf session; Root decision: option (b))

## State
- Released under leafkit/1 (RELEASE.json sha256 2e313b9a…, 9 replays 0 mismatches, 83/83 controls). `lk verify` = INCOMPLETE only for
  "tier float: no replay of a arm64 capture". **`lk gc` has NOT been run** (it needs ACCEPT*); do not run it until verify is ACCEPT*.
- Existing native corpora come from the leaf's own `capture.py` (tModLoader's x86_64 .NET 8 under Rosetta). Their `capture.json` files were
  written after the fact (`arch: x86_64`, schema `leafkit/1-legacy-adapter`). The Steam install is read-only and no arm64 .NET is installed
  (no system changes): the arm64 capture has to come from Steam's own Mono through `lk capture` / ProbeHost.
- Root's reason for requiring both arches: float behaviour really differs (e.g. `(int)NaN` is 0 on arm64, `int.MinValue` on x86_64).

## Files to port (both are one big `static class UndergroundProbe`, standalone `Main`)
- `EnemyProbe.cs` (Cave Bat; modes mixed / flight / loot) and `GraniteProbe.cs` (Granite; modes mixed / flight / loot / expert / focus / natural).
  Both are called as `capture.py PROBE.cs <types> <count> NPC_483=60x1320 [mode=…] [pools=…] [world=… scenario=… hits=…]`; the corpus is one
  `native.json` (not ndjson) and the Lean drivers `replay/Bat.lean`, `replay/Granite.lean` read that exact shape (`cases`, `rules`, `info`, `pools`,
  `natural`, `textures`, …). Keep the JSON shape; leafkit's `.gz` / `Probe.cs` `Case(dict)` contract does not fit these probes as they are, so
  either keep a single-file probe on ProbeHost's Main/assembly-resolution/en-US plumbing or reshape both the probe and the drivers (then every
  corpus has to be recaptured and the old x86_64 ones are no longer comparable).
- `natural` mode (GraniteProbe) loads Main A's `natural-input/world.wld` + `A-native.json` through the game's own `WorldFile` loader with
  several hooks around `clearWorld`, `UpdateTimeRate`, `PostSetupContent` (see REPORT.md stage 2); these need re-checking on Mono.

## APIs Mono 6.13 (.NET Framework 4.x profile) lacks and the replacement
| used in the probes | replace with |
|---|---|
| `System.Text.Json` (`JsonSerializer.Serialize(stream, anonymous object)`, 1 use at the end of `Main`, `using System.Text.Json`) | a small hand-written JSON writer for dictionaries / lists / arrays / primitives / anonymous objects (reflection over properties), or `Newtonsoft.Json.dll` which ships in the Terraria install (`JsonConvert.SerializeObject`); ulong / uint values must stay exact integers; output must be one JSON document with the same key names |
| `Math.Clamp(float|int, lo, hi)` (EnemyProbe 1×, GraniteProbe 2×: player moves clamped to the room) | `Math.Min(hi, Math.Max(lo, v))` for ints; for floats keep the identical result (the arguments are never NaN) |
| `BitConverter.SingleToUInt32Bits` / `DoubleToUInt64Bits` (the `U()` / `UD()` helpers) | `BitConverter.ToUInt32(BitConverter.GetBytes(f), 0)`, `(ulong)BitConverter.DoubleToInt64Bits(d)`; ProbeHost already has `Bits/F32/F64` helpers |
| `FileMode.CreateNew` stream + JsonSerializer | `File.Open(path, FileMode.CreateNew)` is fine; only the serializer changes |
Also check: `RuntimeHelpers.GetUninitializedObject` (3×, fake `Texture2D` / `Asset<T>`; on Mono use `FormatterServices.GetUninitializedObject`), `System.Runtime.Loader` (assembly resolution is ProbeHost's job), `Microsoft.Xna.Framework` structs (`Vector2`, `Rectangle`, `Color` — referenced from the FNA that ships in the install), anonymous-type serialization, `ToHashSet`/`Select` lambdas (fine, C# compiler of the leafkit toolchain), and tuple / range syntax the toolchain's csc may not accept.

## What must come out
1. Captures on **both** arm64 and x86_64 (Mono) for all nine corpora: bat mixed/flight/loot, granite natural/mixed/flight/loot/expert/focus. Update `leaf.json`
   (`captures` + `{corpus:…-arm64|x86_64}` replay args, remove the legacy `capture-*` args or keep them as extra replays), rerun `lk replay`, `lk linkcheck`,
   `lk release` (from the repo root), `lk verify` → ACCEPT*.
2. **Byte-for-byte comparison with the existing x86_64 corpora** (this task's evidence: `capture-2x5zce8o`, `g0w7cfdn`, `iqmethh0`, `0xwqjwxz`, `6s24x0bx`,
   `s1mhfl0u`, `m8idl6dd`, `z2_bf7sh`, `gtegmpz8`, each `native.json`, seeds are fixed so they are deterministic): the Mono x86_64 capture of the same
   case list must equal the .NET 8 x86_64 one in every record (if the JSON writers differ in whitespace, compare parsed JSON key by key, bits as integers).
   Every difference needs an explanation (Mono vs .NET 8 behaviour, e.g. NaN bits, `Math` functions, dictionary order of `info` / `rules`) before the old corpora are
   dropped. Then compare Mono arm64 against Mono x86_64: expect only CPU effects (default NaN sign, `(int)NaN`, …); the drivers canonicalise NaN only for the NaN token.
3. The 83 mutants in `negatives.json` are re-run on the new corpora (`lk negatives . n2`); `g-detour-800` must still be detected by the focus corpus on both arches.
4. After ACCEPT*: `lk gc .lake/original-cavern-enemies --dry-run && lk gc .lake/original-cavern-enemies` (≈ 360 MB: `negatives/n1/*/build`, `builds/b1/{src,ir,lib}`),
   then DATA-ASSESSMENT.md update and the four-item disk report.

## Facts that will save time
- Focus geometry and its statistic: `runs-stage2/detour_stats.py capture-gtegmpz8/native.json` (state-3 frames by distance bucket).
- Run `lk release` from the repo root (relative corpus args are only recognised as captures there).
- Corpus sizes: native.json up to ~600 MB for the 6,000-kill loot corpora; keep the gz option in mind (`lk capture` writes `corpus.ndjson.gz`) only if the drivers are changed to read it.
- Trial: this leaf's capture runs took 6 s (16 cases) to ~2 min (300 cases) on x86_64; the machine was at load 300 during the negatives run (83 mutants ≈ 55 min).
