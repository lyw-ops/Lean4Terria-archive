# OriginalBestiaryProgress — interface

`Lean4Terria/OriginalBestiaryProgress.lean` (+ `OriginalBestiaryProgress/Provider.lean`, generated `OriginalBestiaryProgress/Database.lean`; imports UnifiedRandom only).

```lean
structure Tracker { kills : Array (String × Int), sights : Array String, chats : Array String }
parseSection       : ByteArray → Except String Tracker      -- BestiaryUnlocksTracker.Load (the world file's bestiary section, 8th section)
cavernMonsterType  : Int → Array (Array Nat)                -- NPC.SetWorldSpecificMonstersByWorldID (2×3) from Main.worldID
progressReport     : Tracker → Int → Report                 -- Main.GetBestiaryProgressReport()   (total = 546, amount)
Report.percent     : Report → Float32                       -- BestiaryUnlockProgressReport.CompletionPercent
unlockState        : Tracker → cavern → Provider → Nat      -- one entry's UIInfoProvider UnlockState (0..4)
```
Inputs the caller supplies: the section bytes (`section_offsets[8] ..< [9]` of the world file) and the world id from the world header; a world file whose section is malformed makes `parseSection` fail exactly where `BinaryReader` throws.
`Report.percent` is `amount / total` in Single precision; `amount` is the Single sum of the 0/1 entry states. The exact per-entry `UnlockState` (0..4) is also compared with the original for every entry of every loaded fixture.
Live runtime use: a tracker updated by kills / sightings / chats keeps the same `Tracker` structure (the original tracker is a dictionary of kill counts and two string sets).

Evidence: `RELEASE.json`, `formal-replay.log` (420 fixtures: 11 real world sections — formats v238/v315/v319/v326 — plus synthetic boundary, random, gold-critter, 120 world-id cavern cases, malformed sections; CompletionPercent bits, Single sum and total equal the original on every one;
the embedded 546-entry database equals the real `Main.BestiaryDB` dump), `controls/` (24/25 compiled mutants detected; the only survivor, the empty-database branch, is unreachable because the database has 546 entries; the earlier survivors — three kill thresholds and the salamander initial value — were closed by the exact-UnlockState comparison), earlier round in `controls-round1*`.
Not covered: journey-mode / multiplayer sharing, the drop-info parts of the entries, `WorldFile.LoadWorld` itself (the section and world id are extracted by the fixture generator).
