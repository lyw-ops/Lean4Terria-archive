# Player voice in the character file — caller contract

2026-11-19. Only `Lean4Terria/OriginalPlayerFile.lean` changed (on top of the equipment release); the
three equipment effect files are untouched. Root wires Session / Hurt / Desktop.

```lean
structure OriginalPlayerFile.Voice where
  variant : UInt8 := 1          -- Player.voiceVariant, the byte stored in the file
  pitchOffset : Float32 := 0    -- Player.voicePitchOffset, the stored single (bits preserved)
Voice.loadedVariant : Int       -- what the game uses after loading: clamp to 1..4

Archive.voice : Voice
Archive.encodePlain … (equipment := archive.equipment) (voice : Voice := archive.voice)
Archive.exportCopy  … (equipment := archive.equipment) (voice : Voice := archive.voice)
```

- For hurt sounds use `archive.voice.loadedVariant` and `archive.voice.pitchOffset`; they map onto
  `OriginalPlayerHurtEffects`' `voiceVariant : Int` and `voicePitchOffset : Float32`. Do not derive the
  voice from `skinVariant` / `Male`: the constructor gives variant 1 and neither changes it.
- Leaving `voice` out on export keeps the stored bytes exactly, including a stored variant outside
  1..4 (the original itself writes the clamped value the next time it saves).
- `Player.voiceOverride` (voice-changing accessories) is run-time state, not stored; it is not in
  `Voice` and must not be persisted.
- All earlier call shapes still compile (`CompatCheck.lean` of the equipment delivery, rebuilt here).
