# RELEASED to Root — 2026-11-19 (voice in the character file)

| file | SHA256 |
|---|---|
| `Lean4Terria/OriginalPlayerFile.lean` (changed again) | `49fbaac1f389e8184f1b0a05c9ebaed79e8776342d03aaa9d7a9a7ef3721422d` |

It replaces `40cc1431…d19891` of the equipment release (kept as
`OriginalPlayerFile.released-equipment.lean`). The three equipment effect files are unchanged:
`87c5de85…` / `f12712ba…` / `484225e7…`, checked by `manifest.py`.

- New: `Archive.voice : Voice` (`variant : UInt8`, `pitchOffset : Float32`), `Voice.loadedVariant`
  (clamp 1..4), optional `(voice := …)` on `encodePlain` and `exportCopy`. Contract: `INTERFACE.md`.
- Native: 10 characters written and read back by the original, decoded identically; 10 Lean-written
  characters with other voices loaded by the original with status Ok and those voices.
- Regression: the equipment delivery's codec drivers, rebuilt unchanged against this module, pass on
  its frozen captures with byte-identical output; existing call shapes compile.
- Negative controls: 14 built and linked, 13 rejected at run time, 1 equivalent.
- Evidence and failures kept: `REPORT.md`; hashes: `source-sha256.json`. Nothing deleted, no commit.

Root's part: read `archive.voice` into the session, feed `loadedVariant` / `pitchOffset` to the hurt
sound, pass `(voice := …)` on export if the session can change it.
