# Response to root-brain/leafkit-feedback.md (11 items)

1. Adapters: `leafkit adapt <leaf>` infers one (formal, exe, driver, corpora by trial runs against claimed lines,
   results file, exe / mutant-source templates, argsList) and lists MISSING fields; verify does the same in memory
   when no adapter exists. Hand-checked adapters added for town-npc-spawn, homeless-npc, wiring-switches,
   mining-tools, accessory-movement (wiring and mining were fully inferred; town/homeless need multi-arg replays).
2. Hash binding: `toolchainLibSha256` bound to `<toolchain>/lib/lean/<name>`; `"path (comment)"` stripped;
   `Terraria.app/...` mapped to the Steam install; `{module, sha256}` entries and module-keyed pins bound to
   `Lean4Terria/<Mod>.lean`; `.lake/`, `.lake.nosync/`, `.lake 2/` and old absolute `<repo>/.lake/` paths remapped.
   Heuristic (guessed) bindings that find no file are notes in legacy mode, not defects.
3. Receipts: receipts next to the replay executable and referenced by `receipt`/`dir`/`evidenceBuild` are walked;
   unit/module source hashes are compared with the working tree (dependency drift = note).
4. Coverage holes: `untested/untestable/unreachable` (results labels or RELEASE fields, or adapter/leaf `holes`)
   become status HOLE, listed in VERIFY.md under "Declared coverage holes"; kit `release` accepts declared holes.
5. Mutant reruns: missing executables are rebuilt with the kit builder from `mutantSource` templates (or old/new on
   the formal source, hash-checked against the recorded mutant hash) into `--scratch DIR` (default: report dir,
   temp dir with `--read-only`); nothing is written into the leaf.
6. Equivalence evidence: `equivalent: {name: {"why", "check": cmd}}`; verify runs the command, rc != 0 rejects.
   Example: `legacy/checks/wallslide_epsilon.py` (exhaustive C over [0.0625,1), 0 differences).
7. Scan: default allowlist for Float64 (worldSurface/rockLayer/maxTiles/Float.sqrt/atan2/...; counted as
   `allowlisted`), per-leaf `scanAllow`; comment markers extended (assum*, unchanged, boundary, out of scope,
   omit*, ignor*, 未建模/假定/边界). IL cross-check not implemented.
8. Refusals: replay lines mentioning refused/skipped/outOfScope/unsupported with a non-zero count are surfaced
   as notes (accessory: 50/44/... per corpus); template driver protocol asks for `refused N of M`.
9. Timeouts: detections with exit 124/137/timeout (recorded or on rerun) listed separately as weak evidence.
   Also: a non-zero exit without mismatch evidence (e.g. usage error) is now INCONCLUSIVE, not DETECTED — this
   was a real false "detection" for homeless-npc's 6-arg mutants until `argsList` alternatives were added.
10. SHA256SUMS*: the newest one (or adapter `sums`) is read and every line checked (town `replay.log` caught);
    RELEASE without a replay-executable hash -> note "replay executable not bound".
11. `--read-only`: writes nothing (report to stdout, rebuilds in a temp dir that is removed).
Plus: CLI warns about the `.lake` state (symlink / missing / iCloud-renamed `.lake 2`) and about old safeio.py
alias checks; verify notes it per leaf.
