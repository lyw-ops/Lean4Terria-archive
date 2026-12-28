# Root review: OriginalWiringSwitches — verdict ACCEPT-WITH-NOTES

1. Tooling: `leafkit verify` = INCOMPLETE (legacy leaf, no adapter; hashes 16/16 ok, scan 0 hard hits). Manual checks below.
2. Hashes: evidence-sha256.json + source-sha256.json recomputed 25/25 ok; replay exe wiringreplay = c931f86c… (RELEASE.json); formal sources match.
3. Replay on recorded capture: `build/wiringreplay replay/replay-input.json` -> `total 17/17 presses; 1965 native events compared`, rc 0.
4. Negatives rebuilt in scratch from controls-r4 mirrors: start-count-3 -> 15/17 (FAIL start_cluster) DETECTED; edge-bound-zero -> 15/17 DETECTED. 15/15 recorded DETECTED, 0 survivors, no equivalents claimed.
5. CIL spot check: Wiring.HitSwitch lever branch IL_0288..02dd (frameX/18*-1, `% 4`, `bge -1` -> +2, y offset, PlaySound 28, TripWire(x,y,2,2)) vs Lean `hitSwitch`: identical, incl. signed-rem semantics. HitWire counts 4 (start) / 3 (new), neighbour order down/up/right/left and the x,y >= 2 edge bound match.
6. Scan: no sorry/axiom/opaque/unsafe; Float64 only worldSurface/maxTilesX; no stub provider. `default` only for out-of-range tile read.
Notes:
- Thin fixture: 7 circuits, 17 presses. Detection power rests on hand-built circuits (start_cluster was added specifically to kill start-count-3); logic not exercised by any circuit (e.g. >2 colours reaching one cell via loops with actuators on the loop, netMode!=0, every colour with `_toProcess` count reaching 0 then re-queued twice) is unverified.
- `no-dedup-counts` is "detected" only by TIMEOUT (exit 124, infinite BFS) - valid but weak evidence; no mismatch trace.
- Lever's own TileFrame treated as a no-op (declared assumption, held in native runs); anything but Switch 136 / Lever 132, junction boxes and pixel boxes return `unsupported`.
- Mech sound uses a backend flag (`mechPlaying`) modelled as input; the "playing" branch is not natively exercised (host fakes State = Stopped).
