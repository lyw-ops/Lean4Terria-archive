# Tile-hit caller integration delivery

The assignment began as a read-only audit, then parent explicitly transferred
ownership of BankMining/ChestMining/HammerForeground and a new accumulator module.
Those four production files now implement the precise local call points. Session,
Combat,Health,Desktop,native and the previously released effect algorithms were
not changed by this agent. Default optional effects=None preserves old callers.
INTERFACE.md gives the exact stable API and remaining parent wiring.

The implementation uses one World.random and one recursively threaded FX pool.
Every supported true KillTile prefix runs before that call's drop/clear/framing.
Failed hits have their prefix too, independent of AddDamage cache changes.
Both Chest↔Bank bridges carry the entire FX and replace it on return. A directly
mined workbench cell emits once before removal, while later still-active cells
emit during destroyObject recursion. Candles can drop inside that recursion.
Hammer's effectOnly flag is temporary: its3 dust calls are followed by the actual
standalone dig sound before candle framing, and nested candle kills use normal
sound+10 dust. Generation skips the appropriate original shape effects block.
Unsupported effects are explicit boundaries before tile clear/item drops.

## Verification performed

All four production modules, plus the unchanged effect dependency, compile into
a private lib without writing .lake/build. Eight runtime integration checks pass:
failed direct candle; Chest.advance→Bank bridge; failed ground19; successful ground19
before drop; nested left-bench/candle/right-bench/drop sequence; Chest.candles bridge;
hammer effectOnly-dust→dig→normal-candle; unsupported phase stopping before clear.
Expected stages are composed independently using the previously native-validated
OriginalTileHitEffects primitive and known AddDamage/drop samples. Compare complete
RNG table/cursor, particle position/velocity/scale/frame bits, pool reservations,
resolved sound fields/order, drop order and boundary behavior. This is new caller
regression evidence, not a fresh native full-client trajectory.

Existing headless compatibility replays pass: Bank2800/2800 frames;Hammer3824/3824
frames across20 scenarios,6624 frames total. The Bank harness was copied privately
and its outdated positional Header.mk changed to a named record; no gameplay
expectation was changed. These historical harnesses reseed frame RNG from native
baseline counters and provide frame-side inputs, so they are compatibility checks,
not new independent continuous full-Session proofs. Their native records were read
without modification. Root's forthcoming integrated four-stream replay remains
necessary for the full client claim. No separate complete chest-native suite was
rerun in this child delivery; Chest bridge behavior is covered by the new checks.

Four negative controls compile private mutated modules successfully, then fail
runtime assertions: missing failed-hit prefix; lost Chest→Bank FX; omitted hammer
dig; ignored effectOnly. Per-case compile/runtime logs and mutation-results.json
are receipts. The final harness includes all eight positive checks. These use
private olean compilation and Lean runtime execution; no native C executable or
GUI check is claimed for this caller suite. The underlying effect algorithm's
prior140 native KillTile/910 NewDust/454 birth/50 dig tests remain in its own
unchanged original-tile-hit-effects directory.

## Audit findings and scope

Two critical ordering details came directly from owning CIL: PoundTile/SlopeTile
add a direct dig PlaySound after their effectOnly KillTile; PickTile still calls
failed KillTile when fresh-slot zero damage returns without an AddDamage sample.
Integration must not attach effects only to removed tiles or changed caches.
The initial source snapshot and audited-source-sha256.json preserve the read-only
baseline; production-source-sha256.json binds the final authorized implementation.

No new native client nested removal trajectory, complete wood7 lifecycle, wall
sound/dust implementation, actual audio backend submission, DrawDust comparison,
GUI, save, packaging or four-stream joint acceptance is claimed. Parent owns
those integrations and the shared build. Other tile effects stay explicit
boundaries rather than being silently represented by generic dust or dummy RNG.
The previous World.draws/Result.effects counters retain their original narrow
meaning and must not be read as total client visual sample counts.

Early private harness attempts exposed an outdated Header constructor and a glob
that accidentally included fg_tables metadata; the former was converted to the
same named fields, and the latter was filtered to the20 JSON files with ticks.
A second mutation run hit an existing broken .ilean symlink during parent's
concurrent rebuild; the private harness now checks symlink presence correctly.
These setup failures are excluded from the passing logs. Runtime record indentation
was corrected before final production compilation and source freeze.

No original installation execution or write was needed in this audit/integration
round; original CIL/recordings were reused read-only. No GUI, network/Git action,
API key or save-file access was used. All evidence writes stay in the assigned
private directory, plus the four formally transferred production source files.

RELEASE: the four production files have been frozen since the hashes sent to
parent; only private verification/documentation followed. They are released for
parent's Session integration and full joint validation.
