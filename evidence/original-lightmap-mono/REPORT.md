# OriginalLightMap — shipped-Mono runtime gate (supplement)

Follow-up to the released leaf `Lean4Terria/OriginalLightMap.lean`
(sha256 `17aeaf5a68892616e5e197ecdb34de5294ed4a3634bf31d1551c81c949a123a0`, evidence
`../original-lightmap/`, frozen and unchanged). Question from Root: the release was compared on
RyuJIT/.NET 8; does the **shipped macOS runtime** produce the same bits, in particular for the
only two-multiplication float chain, the water decay `acc * (water.c * r)` in `BlurLine`?

**Result: yes. The real `LightMap.Blur` running inside the shipped Mono 6.13 runtime, on both the
arm64 slice (what the game runs on this Mac) and the x86_64 slice (Rosetta), matches the released
Lean module bit for bit. A variant that evaluates the water chain in double is rejected on the
same native corpora.** No source change is needed; the formal source and its release are
untouched. The earlier statement in `../original-lightmap/REPORT.md` that Mono was "not executed"
is now superseded by this supplement (that report is kept frozen, including its disclosure that I
removed my own scratch directory `build-try1` twice; nothing was deleted in this task).

## Runtime actually executed

* Launcher: physical copy of the installed `Terraria.app/Contents/MacOS/Terraria.bin.osx`
  (sha256 `3160dcd66552243573c233d0cfc9118a13a548ff7c1c3ee37e7878f7d6644450`, verified equal to the
  installed file in every run), universal `x86_64 arm64` (MonoKickstart with the bundled Mono),
  renamed `LightMapMono.bin.osx` so the kickstart loads `LightMapMono.exe` — the established
  `Probe.bin.osx` host pattern of `original-forest-spawn`.
* Reported by the runtime itself (`Mono.Runtime.GetDisplayName`, `RuntimeInformation`):
  `6.13.0 (main/bac5187f)`, CLR `4.0.30319.42000`, 64-bit, `ProcessArchitecture = Arm64` for the
  arm64 run and `X64` for the Rosetta run, `ProcessorCount = 14`, `MONO_ENV_OPTIONS` empty.
* Framework: physical copies of every regular file in the installed `Contents/Resources`
  (mscorlib `d5c8e4e6…`, System*, Mono.*, I18N*, `FNA.dll` `46d201f5…`, `monoconfig`,
  `monomachineconfig`, **unmodified** `Terraria.exe` `d52c7ea7…77103e0`; identity not renamed) and
  of `MacOS/osx` native libraries; per-file hashes in each `capture.json`.
* Settings: the shipped `Terraria` launcher script sets no Mono options (only `DYLD_LIBRARY_PATH`,
  Steam overlay insertion, and re-exec with `arch -arm64` when started translated), so the probe
  ran with a cleared environment (`PATH`, private `HOME`/`TMPDIR`, `DYLD_LIBRARY_PATH=./osx/`,
  dummy SDL drivers) — the JIT therefore uses the bundled runtime's defaults, as the game does.
* Command (arm64): `sandbox-exec -f mono.sb /usr/bin/arch -arm64 …/LightMapMono.bin.osx corpus.bin
  20261119 water,rng,maps` with cwd `…/LightMapMono.app/Contents/MacOS` (exact argv in
  `capture.json`). x86_64 identical with `-x86_64`.
* Jail: `mono.sb` denies every write outside the run directory and every read of the Steam tree
  and of the real save trees; the installed `Terraria.exe`, `TerrariaServer.exe`, `FNA.dll(.config)`,
  `mscorlib.dll`, `System.dll`, `System.Core.dll`, `monoconfig`, `monomachineconfig`,
  `Terraria`, `Terraria.bin.osx`, `TerrariaServer.bin.osx` and the real save trees were hashed
  before/after every run — unchanged (`input-integrity.json`). The installed game was never run.
* The probe `MonoLightProbe.cs` is the released `LightProbe.cs` with only runtime-API substitutions
  (Mono-available `BitConverter` calls, `AppDomain.AssemblyResolve` from the exe's embedded
  ReLogic) plus the new water scenarios; it is compiled by Roslyn **only as a compiler** against
  the copied Mono assemblies (`-nostdlib`, no .NET 8 references). The game code under test runs
  from the unmodified exe; reflection only. Same corpus format, so the **released replay executable
  `../original-lightmap/build-release/ReplayLightMap` (sha256 `4c7f7ce3…ec76bf42`) is reused
  unchanged** — no new build of the formal closure.

## What was probed

(a) Targeted water counterexamples through the real method. `gen_targets.py` picks, for 12
explicit `_random` seeds (0, 1, 12345, 2^48−1, `0xBAB2DFB46C26`, 7 random; both water factors
`r = 0.98f` and `0.99f` occur), source values per channel where Single evaluation
`f32(A * f32(w * r))` and double evaluation `f32(A * (w * r))` differ. Each becomes a 1×6
all-water map with the source at (0,0) and the seed injected into `_random`; the native
`LightMap.Blur()` is run twice (multi-threaded and calling-thread variants) with a getter between,
so cell (0,1) receives exactly one native water decay (later lines and the second Blur leave it
unchanged). The release replay compares that cell's bits after every op and matches, and the
released module computes exactly the Single chain there, so all 36 target channels are native =
Single prediction ≠ double prediction (targets were constructed so the two differ; e.g. target 0
X: native `1065909298`, double would give `1065909299`, as the double variant's first mismatch
shows). Supplement only: the probe's own `acc*(w*r)` under the same JIT, 24 cases,
24/24 Single, of which 14 differ from double.

(b) Real `LightMap.Blur` on small mixed-water maps (7×5 … 22×15, masks mixing water with every
other mode), six explicit random states incl. 0, 2^64−1, 2^48−1, re-seeded mid-sequence, five
consecutive Blurs each (multi-threaded and calling-thread), a 16×12 all-water map with six
consecutive Blurs on the constructor's own seed; plus the complete FastRandom corpus and the
released map suite (narrow/non-square, paddings, RGB, liquids, thresholds/specials, custom
decays, resize/clear/stale/wrap/negative/zero sizes, out-of-domain forced Blurs, forest frame).
The engine scenarios (which need `Main`'s static state) were not repeated: their float work is
single binary operations already covered by the gate argument and the .NET 8 release.

## Results (every field and every channel bit after every op)

| capture | runtime / arch | ops | native faults | RNG cases | checks | release replay | double-water variant |
|---|---|---|---|---|---|---|---|
| `mono-arm64-5xp9ei7g` (water only) | Mono 6.13 arm64 | 237 | 0 | 0 | 44,179,044 | **0 mismatches** | 8,239 mismatches |
| `mono-arm64-4wkvhs13` | Mono 6.13 arm64 | 770 | 24 | 2,974 | 139,061,265 | **0 mismatches** | 57,785 mismatches |
| `mono-x86_64-e0_yskbg` | Mono 6.13 x86_64 (Rosetta) | 770 | 24 | 2,974 | 139,061,265 | **0 mismatches** | 59,003 mismatches |

The double-water variant (`controls/double-water/OriginalLightMap.lean`, only the water channel
expression changed to `(acc.toFloat * (w.toFloat * r.toFloat)).toFloat32`) was built with the same
private pipeline (`build.py`, bound copy → lean → C → object → `link.rsp` → exe `8aeec40a…`) and
fails first at `water-target-0-mt` `_colors[1]` on every corpus: the gate is discriminating, and
the shipped runtime takes the Single branch.

## Conclusion and residual scope

The released `OriginalLightMap` equals the shipped macOS Mono 6.13 runtime (arm64 and x86_64) on
these inputs, including the only expression whose result depends on intermediate precision. What
this does NOT add: no lit-tile scanner, sources, frame cadence or renderer (all still pending as in
the release INTERFACE); the formal `lightAt` remains the depth approximation. Engine-level
`LightingEngine` scenarios were verified on .NET 8 only (single-operation floats).
