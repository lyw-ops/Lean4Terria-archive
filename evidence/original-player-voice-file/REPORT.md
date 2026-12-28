# Player voice in the character file

2026-11-19, Claude session, supplement requested by Root. Written: `Lean4Terria/OriginalPlayerFile.lean`
(assigned) and this directory. The equipment effect files, the delivered
`.lake/original-player-equipment/`, shared builds and every other source are unchanged; nothing was
deleted and nothing committed. The module as released with the equipment delivery is kept here as
`OriginalPlayerFile.released-equipment.lean`.

## Layout, from fresh IL dumps (`il/`)

- `Player.Serialize` IL_0866..087a: after the third `EquipmentLoadout`, `voiceVariant` as one byte
  (`conv.u1`) and `voicePitchOffset` as a single; then the refunds and the dialogue list.
- `Player.Deserialize` IL_0f84..0ff3: the byte is read for release ≥ 280 (older files get 1 for male
  skins and 2 otherwise), the single for release ≥ 281 (older files get 0).
- `Player.LoadPlayer_LastMinuteFixes` IL_0020..002e: `voiceVariant = Clamp(voiceVariant, 1, 4)`. The
  pitch offset is not touched. `voiceOverride` is neither written nor read.

The fresh `Player.Serialize` dump is byte-identical to the one of the equipment delivery.

## Native evidence (desktop `Terraria.exe`
`d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`, private copy, sandbox, installed
hashes unchanged)

`voice-6detrz2l/native.json`, `voice-decode.log`. A new `Player` has `voiceVariant` 1, pitch 0,
`voiceOverride` 0; setting `skinVariant` 4 makes `Male` false and leaves the variant 1.
**10 characters written by the real `InternalSavePlayerFile` and read back by the real `LoadPlayer`
(status Ok):** variants 1–4 with pitches 0, 0.3, −0.125, −0.75, 1, 1e-7 and −2/3 (bit pattern
0xBF2AAAAB), male and female skins, one with equipment, a favourited loadout piece and cursor / guide
items, one dead; and the out-of-range variants 0, 7 and 200. `voiceOverride` 3 before saving is 0 after
loading. Lean's `decodePlain` gives the byte the original wrote, `loadedVariant` equals the variant
the original has after loading (0 → 1, 7 → 4, 200 → 4), the pitch bits are equal, and everything the
equipment delivery compared (equipment, loadouts, inventory, life, appearance) still is. Encoding with
nothing changed returns the original bytes.

`readback-hly8ceh8/native.json`, `voice-verify.log`. **10 plaintexts written by Lean with a declared
new voice** — together with the equipment, cursor and death edits of the equipment delivery — **loaded
by the real `LoadPlayer` with status Ok and the declared voice:** same variant with −0 over a stored
+0, variants 1, 2, 4, the stored variant left alone (parameter omitted), 0 (loads as 1), 9 and 255
(load as 4), pitches −1, 1/3, 0.25, 0.1, 0x3F000001 and +infinity, all bit-exact. The original's own
re-save of each loaded player stores the clamped variant and the same pitch bits, which Lean reads back.

Regression of the equipment delivery, with its own unchanged drivers rebuilt against this module
(`build/oldcodec`, `build/oldcompat`): the four old characters decode as before, the edited output is
**byte-identical** to the released `lean-written.json`, the old original read-back verifies, and every
existing call shape compiles (`old-codec-decode.log`, `old-codec-verify.log`). `VoiceCompat.lean`
compiles the new call shapes.

## Negative controls

`controls.py`, `controls/results.json`, `controls.log`: **14 single text edits of the voice code; all 14
build and link; 13 are rejected at run time** (offset of the record, offset and interpretation of the
pitch, variant read from the neighbouring byte, three clamp faults, five write faults). Not detected:
`write-pitch-rounded-to-double-text`, which multiplies the pitch by 1 before taking its bits — an
equivalent edit, my mistake in choosing it. A first run (`superseded/controls-first-12-of-14`) also
missed `write-pitch-compared-by-value`; no declared edit changed only the sign of a zero pitch then. One
was added and the phases and the controls were rerun.

## Failures kept (`superseded/`)

- `voice-iy_kmx4g-cast-error`, `voice-capture-first-cast-error.log`: my probe read an `sbyte` field as `int`.
- `voice-gq1vbepy-no-local-player`: one of the ten files came back with load status 2. `PlayerFrame`
  reaches `Main.LocalPlayer` through `CanShareArmor` when a favourited loadout piece could fill an empty
  slot, and the fixture had no local player. It now has one, as the game always does.
- Two incomplete read-back runs started without their input file, and the read-backs of the two earlier
  sets of declared edits.

## Not covered

Hurt and other sounds themselves, `voiceOverride` from accessories, the character-creation UI, files
older than release 326 (the module refuses them as before), and all wiring: Root.
