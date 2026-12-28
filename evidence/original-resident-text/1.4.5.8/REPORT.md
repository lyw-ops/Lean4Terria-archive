# Resident dialogue text (Guide / Old Man / Help, en-US) — Terraria 1.4.5.8 vs `Lean4Terria.OriginalResidentText`

## Result

`TOTAL all identical` (`results.txt`); 8 / 8 negative controls report differences (`negative-control.txt`).

| Check (vanilla, private host) | Lean | Identical |
|---|---|---|
| en-US manifest resources of `Terraria.exe`: names, order, byte lengths | `Image.parse`, `languageFiles`, `vanilla1458EnUS` | 7 / 7 files |
| Dictionary keys and insertion order | `load` → `Dict.order` | 20279 / 20279 |
| `LocalizedText.UnformattedValue` after the copy commands | `Dict.raw?` | 20279 / 20279 |
| `Language.GetTextValue`, base environment (day, player "Ann"), **every key** | `Dict.getTextValue` | 20279 / 20279 |
| `Language.GetTextValue` of every key with a `{`: night, yoraiz0r, rebound | same | 3 × 2643 / 2643 |
| `GetValueIfConditionsMet` outcome (implied by the vanilla value) | `Dict.textIfConditionsMet` | all, 4 environments |
| `PlayerInput.GenerateInputTag_ForCurrentGamemode(true/false, t)`, all 60 known triggers | `inputTag` | 4 × 120 / 120 |
| `Lang.dialog` 82–92, 170–223, 331, 401–404 | `Dict.dialog` | 70 / 70 |
| `NPC.GetChat()` Old Man: day, night weak, night life ≥ 300 / def < 10, night strong, remix day | `oldManChat` → `Dict.lineText` | 5 × 40 / 40 |
| `NPC.GetChat()` Guide: day, night, blood moon | `OriginalForestGuideDialogue.guideChat` → `Dict.lineText` | 3 × 40 / 40 |
| Synthetic files through vanilla `LoadLanguageFromFileTextJson` (comments, trailing commas, repeated key, escapes) | `Json.file` → `Dict.update` | 4 / 4 keys; 2 Newtonsoft-only files refused as boundaries |
| `Main.HelpText` language probe `GuideHelpText.Help_1063/1064/1065` | `Dict.helpLangKey` | no Bartender `[false, true, true]`, Bartender `[true, true, true]` |

Placeholder coverage (the 636 texts that are `VariableText`s; per environment how many are formatted vs. shown raw
because a condition failed or a variable is `null`): base 255 / 381, night 283 / 353. Every boolean condition of the
target-adjacent texts is seen both ways (`?Day`, `?BloodMoon`, `?Eclipse`, `?Rain`, `?HardMode`, `?Homeless`, the seven
`…Defeated`, `?InputTriggerUI_TrashEnabled`); town-NPC names both absent (`null` → raw text) and present; `{PlayerName}`
and `{WorldName}` with braces and non-ASCII in the value (`Zoë {0} %s`, `Wörld {1}`: arguments are not re-formatted);
`{InventoryKey}` (`Main.cInv`), `{InputTriggerUI_Trash}` both ways, `{ToggleArmorSetBonusKey}` both ways,
`{WorldEvilStone}` both ways, counts (`{AnglerCompletedQuestsCount}`, `{TotalDeathsCount}`). Per-call variables such as
`{BiomeName}`, `{ItemName}` are not global substitutions: `GetTextValue` shows them raw, and so does the module.

The texts the user asked for, all in the tables above: initial Guide lines day 174–176 (175 / 176 plain, 174 with
`{PlayerName}`), night 173, blood moon 170–172, `GuideSpecialText.*`, `GuideChatter.*`; Help 177–223, 331, 401–404,
`GuideHelpText.Help_1063` (`{Bartender}`), `Help_1064`, `Help_1065` (`{InputTrigger_InteractWithTile}`,
`{InputTrigger_UseOrAttack}` → `Right Click` / `Left Click` from `Controls.RightClick` / `LeftClick`),
`GuideHelpTextSpecific.Help_1100…1160` (`{Merchant}`, `{TaxCollector}`, `{InventoryKey}`, `{WorldName}`); Old Man
82–84 / 85–88 / 89–92.

## Module: `Lean4Terria/OriginalResidentText.lean` (pure, no IO, no bundled text)

Entry: `load (exe : ByteArray) : Except Boundary Dict` — the caller reads the player's own `Terraria.exe` (read only)
and passes the bytes. Then:

```lean
open Lean4Terria.OriginalResidentText
let d ← IO.ofExcept (load (← IO.FS.readBinFile terrariaExe))        -- once (7 files, 20279 keys)
let e := env d { playerName, worldName, dayTime, bloodMoon, hardMode, crimson, npcs := activeNpcsInSlotOrder } {}
let chatText ← IO.ofExcept (d.lineText e state.text)                 -- Line.toKey → Language.GetTextValue
-- → OriginalForestChatLayout Input.text; Old Man: oldManChat day remix lifeMax defense rng
let langKey ← IO.ofExcept (d.helpLangKey e)                          -- → OriginalForestGuideDialogue.helpText / helpButton
```

* Stage 1, reading: `Image.parse` (MZ / PE32 / PE32+ → sections → CLI header → metadata root → `#~` row counts and
  ECMA-335 row widths of tables 0x00–0x27 → `ManifestResource` rows → bytes at `Resources RVA + Offset` with the
  4-byte length; each range checked against the CLI resource directory and the file), `languageFiles` (vanilla's
  `StartsWith("Terraria.Localization.Content." + culture)` / `EndsWith(".json")`, table order), `decodeResource`
  (`StreamReader`: UTF-8, BOM dropped, < 2 characters stops vanilla's loading → boundary), `Json.file`
  (Newtonsoft subset: `//` and `/* */` comments, trailing commas, `dictionary[k] = v` for a repeated key — 1.4.5.8 has
  three), `Dict.update`, `Dict.processCopyCommands` (`{$(\w+\.\w+)}`, insertion order, ≤ 100 rounds).
  `Dict.files` / `isVanilla1458EnUS` report what was read.
* Stage 2, substitution: `VarText.create` / `tryFormat` / `appendFormat` (the `VariableText` regex, conditions before
  variables, `{i}` by first occurrence, .NET composite format for `{{`, `}}`, `{n}`), `Env` with `resolve`
  (vanilla's 65 global names; a name outside them is `null` like vanilla), `env d world keyboard` building every
  substitution from `World` / `Keyboard` (`defaultBindings` = the "Custom" profile initialised from preset 1, the
  `PlayerInput.Reset` keyboard block; `localizeKey`; `inputTag`).
* API: `getTextValue` (vanilla-faithful, missing key → key), `text` (strict, missing key → boundary), `dialog`,
  `lineText` (`Line.toKey`), `textIfConditionsMet`, `helpLangKey`, `oldManChat`, `raw?`, `exists`.

## Boundaries (explicit `Boundary`, never a guess)

`image` / `resource` (not a PE/CLR image this reader handles; a range outside the resource directory; a non-embedded
resource; UTF-16/32 BOM; invalid UTF-8; < 2 characters), `json` (single quotes, unquoted names, non-string values,
`$` variant keys, non-ASCII whitespace outside strings — Newtonsoft accepts the first two, shown by the synthetic files),
`format` (`\w` on a non-ASCII character inside a placeholder candidate; composite items other than `{n}`; unpaired
braces / out-of-range index, where vanilla throws `FormatException`), `unknownSubstitution` (a vanilla global the
caller did not supply: `World.homeless`, `zoneGraveyard`, `anglerQuestsFinished`, `deathsPVE` are `Option`s; with them
unset the night texts report `AnglerCompletedQuestsCount` ×2, `Homeless` ×1, `TotalDeathsCount` ×3), `missingKey`
(strict `text`), `unsupported` (a pending `nextDialogue` in `oldManChat`). `inputTag` of a trigger vanilla does not know
is `none`. `Line.none` is the empty chat text.

## Not covered

* Gamepad input tags (`GenerateGlyphList`): the environment is keyboard and mouse only.
* Resource packs (`LoadFromContentSources`), other cultures (the reader takes `culture`, but only en-US was replayed),
  `AddVariant` (`$` keys: none in en-US), `Language.SelectRandom` (special event texts).
* A UTF-8 BOM: implemented as `StreamReader` drops it; no 1.4.5.8 en-US file has one, so it is not exercised.
* `Main.FavoriteKey` other than the default `LeftAlt` (an enum static the host op cannot set).
* `Main.HelpText` pressed as a sequence: its line selection was replayed in `.lake/original-forest-guide-dialogue`;
  here every Help key's text and the `Help_1063…1065` language probe.

## How it was run

* `capture.sh`: guards (`probe/tools/private_binary.py`: Steam `Terraria.exe` d52c7ea7…03e0 and `TerrariaServer.exe`
  513d8295…1eaa vanilla before and after; every written binary a regular, singly linked file inside `probe/`, no shared
  inode with Steam), private `TerrariaServer.exe` copy (Main.LoadNPC stub), `Probe.exe`, `probe/rt_capture.py`
  (headless, no window; seed-42 world copy, `LanguageManager.Instance.SetLanguage(1)`), `probe/rt_tolean.py` →
  `cases/text.txt`. Real save directory: 0 files newer than the capture (`probe/work/real-saves-check.txt`).
* The host runs `TerrariaServer.exe`, whose en-US resources are byte-identical to the desktop `Terraria.exe`'s;
  `rt_tolean.py` checks this. Its manifest lists `NPCs.json` and `Projectiles.json` in swapped order; no key occurs in
  two files and copy commands are expanded to a fixpoint, so that changes only insertion order, never a value. The Lean
  module and the key-order check use the desktop `Terraria.exe`.
* Environments: `base`; `night` (night, blood moon, eclipse, rain, hard mode, crimson, all substitution boss flags,
  Bartender / Merchant / Tax Collector `"Taxman {Merchant}"` / Angler / Golfer via `NPC.NewNPC`, talking to the homeless
  Bartender, 7 quests, 3 deaths, `DisableQuickTrash`, `DisableLeftShiftTrashCan`, `ReversedUpDownArmorSetBonuses`,
  `cInv = "I"`); `yoraiz0r` (its keyboard block equals the default); `rebound` (the profile's keyboard `KeyStatus` lists
  edited in place: multi-key, cleared, `Mouse3`). The replay feeds the Lean environment the values read back from the
  host (statics, every active NPC's type and `GivenOrTypeName`, `ZoneGraveyard`, talk NPC's `homeless`).
* `replay.sh` builds the module privately (`build.sh`, shared oleans only read) and runs `replay/ResidentText.lean`
  against the local `Terraria.exe`; `replay.sh --mutant` runs the controls: no-copy, no-raw-fallback, cond-invert,
  no-localize, default-bindings, homeless-false, no-player-name, oldman-and.
* `disasm.sh` re-dumps the 111 methods read from the desktop `Terraria.exe` into `probe/il-desktop/` (`il.SHA256SUMS`).
* `cases/text.txt` and `probe/work/rt.json` hold vanilla strings captured from the local install, for the replay only;
  the module carries none.
