# Guide right-click, Help button and close, vanilla 1.4.5.8 (desktop, Classic, single player)

This covers the ordinary daytime talk with the Guide:
* eligibility at the mouse-frame and reach edges;
* the opening line and its `Main.rand` draw;
* every Help press through several full cycles;
* the close when the player walks out of reach;
* the chat panel's Close button.

The real methods run through the private Mono host on the complete seed-42 small world, the fixture of
`../../original-forest-spawn/1.4.5.8`. The Guide is in slot 1 at (33631, 4856), 18 × 40. The Old Man is in slot 0
(type 37), and player 1 is spawned with `myPlayer = 1`.

The Lean transcription is `Lean4Terria/OriginalForestGuideDialogue.lean`. It holds the pure input and dialogue state
only; widgets and gameplay wiring are left to the caller.

## Results

| check | result |
| --- | --- |
| mouse at the Guide's draw-frame edges (`hover mx/my`) | **8 / 8**: x ∈ [33620, 33659], y ∈ [4840, 4895] open the chat, one pixel outside does not |
| player swept across the reach edges, mouse on the frame (`hover px/py`) | **360 / 360**: player x ∈ [33533, 33743], y ∈ [4759, 4943] open the chat |
| opening line, 40 different streams (`hover chat`) | **40 / 40** (174 × 15, 175 × 12, 176 × 13) |
| `Main.rand` after every one of the 408 hover calls (whole 56-entry table) | identical; 240 calls opened the chat with exactly **1** draw (`Next(3)`), 168 drew nothing |
| Help presses, 6 contexts × 110 (chained `Main.helpText`) | **660 / 660** (`helpText` and the line after each press) |
| opening line in the post-Help hard-mode world, seed 777 / 778 (table included) | identical: **2** draws (`Next(8)` chatter roll, then `Next(3)`) |
| `Player.Update` with the player moved 1 px further left per update | **120 / 120**; closes at update 59 (player x 33532, one px past the reach edge), sound 11 |
| Close button (`CloseNPCChatOrSign(false)`) | identical (`talkNPC -1`, text `""`, corner item 0, sound 11) |
| **total** | **1191 / 1191** |
| negative controls | 10 / 10 detected (see below) |
| full re-capture (`./capture.sh`) | `cases/guide.txt` reproduced byte for byte |

Rerun:
* `./replay.sh` builds privately into `build/` and replays, writing `results.txt`.
* `./replay.sh --mutant` runs the negative controls, writing `negative-control.txt`.
* `./capture.sh` re-captures through the host (about 6 s). It checks that the Steam assemblies and the real saves are
  untouched (`probe/work/real-saves-check.txt`).
* `./capture.sh --replay` regenerates only the case file.
* `./disasm.sh` re-disassembles both assemblies and writes `il.SHA256SUMS`.

## Which `Main.rand`: not the player phase

You asked about the "player-phase RNG". That is not where this happens.

* **Opening a chat.** The right-click runs in the draw pass, not in `Player.Update`:
  `DoDraw → DrawInterface_39_MouseOver → DrawMouseOver → HoverOverNPCs → SetTalkNPC; npcChatText = GetChat()`.
* **The panel buttons.** These also run in the draw pass:
  `DrawInterface_23_NPCSignsDialog → GUIChatDraw → NPCChatPanel.Draw → DrawButtons → NPCInteraction.Interact`.
* **Why that matters.** `DoDraw` swaps no generator. Every update phase ends its `Main.SwapRandom` scope with
  `RandomSwap.Dispose`, which puts back the previous `Main.rand`. So `GetChat` draws from the **base `Main.rand`**,
  the one live between update phases, not from the `"UpdatePlayers"` stream.
* **What the capture shows.** It seeds that base generator directly and matches the whole table after each call.
* **Draw counts.**
  * `HelpText` and the hover tests draw nothing.
  * The out-of-range close (the only part that does run in `Player.Update`) draws nothing either.
  * An ordinary daytime Guide line costs exactly one `Next(3)`, giving 174 + r.
  * In hard mode `GetChat` rolls `Next(8)` first (twice with a Tax Collector present).

`Main.DrawNPCChatButtons` (in the evidence folder) has **no caller** in 1.4.5.8. It is legacy. The live buttons are
`NPCChatPanel.DrawButtons` → `NPCInteraction.Interact`:
* `GuideTip`: sound 12, then `Main.HelpText()`, then `DoNPCPortraitHop`.
* `CloseChat`: `CloseNPCChatOrSign(false)`.

## Lean: `Lean4Terria/OriginalForestGuideDialogue.lean`

It imports only `OriginalGreenSlime`, for `Rng` (`UnifiedRandom` with its visible table).

* **`reachRegion tileRangeX tileRangeY body`** is `TileReachCheckSettings.Simple.GetWorldRegion(player, 0)`.
  * The ranges are capped at 20 tiles (captured: 5, 3).
  * The tile span is `(int)(x/16)` … `ceil((x+w)/16) − 1`, widened by the ranges.
  * The rectangle's width is `last*16+15 − first*16`. A `Rectangle` excludes its right edge, so the region covers up to
    pixel 14 of its last tile. With the Guide's hitbox starting on pixel 15 of tile 2101, the region's exclusive end
    (33631) just touches it, and one pixel less changes nothing. That is why the reach negative control is "one pixel
    wider".
* **`mouseRect`, `Npc.hoverRect`.**
  * The mouse is the 1 × 1 rectangle `DrawMouseOver` builds.
  * The NPC test rectangle is the draw frame standing on `Bottom`.
* **`hover input player npcs chat rng state`** is `Main.HoverOverNPCs`.
  * NPCs are scanned in slot order. The first NPC whose frame the mouse touches ends the scan (the vanilla `return`).
  * Skip rules: types 85 / 341 / 629 or aiStyle 87 with `ai[0] == 0`, 694 with `ai[3] == 3`, 690, 488.
  * Talkable: town NPCs and 105 / 106 / 123 / 354 / 376 / 579 / 453 / 589, whose **hitbox** (not the frame) meets the
    reach region.
  * Blockers: projectile 651 owned, stinky, `mouseInterface`, dead.
  * Hovering an eligible NPC sets `noThrow = 4`, `HoveringOverAnNPC` and the chat bubble.
  * A right click with `npcChatRelease` clears the release. If it is a new NPC and no tile interaction happened this
    frame, it closes windows, runs `dropItemCheck`, `SetTalkNPC(i)`, `npcChatText = GetChat()` and sound 24.
  * Widget work is returned in `Effects`.
* **`dropItemCheckNoThrow`** is the head of `Player.dropItemCheck`: `noThrow = 0` unless the inventory is open, then a
  count-down. This is why the captured `noThrow` is 0, not 4, right after a chat opens. The rest of `dropItemCheck`
  (mouse / guide / reforge items) belongs to the caller.
* **`guideChat chat rng`** is `NPC.GetChat` for type 22. Its branches in IL order:
  1. special event texts;
  2. blood moon `Next(3)` → 170–172;
  3. lanterns;
  4. eclipse;
  5. slime rain;
  6. night → 173;
  7. hard mode with a Tax Collector → `Next(8)` Chatter_1;
  8. hard mode → `Next(8)` Chatter_2;
  9. `Next(3)` → 174–176.
* **`updateClose`** is the talk-close block of `Player.Update` (`IL_6ced` … `IL_6dc6`). The chat stays open while the
  reach region meets the NPC hitbox, `chest == -1`, the NPC is active and no tile entity anchor is in use. Otherwise it
  runs `SetTalkNPC(-1)`, corner item 0, empty text, and sound 11 if no chest is open.
* **`closeButton`** is `CloseNPCChatOrSign(false)`: the same three writes and sound 11.
* **`helpText` / `helpButton`** is `Main.HelpText` (no draws).
  * `helpFlags` holds the inventory, stats and NPC census locals 0 … 41.
  * Each press does `helpText++`.
  * It then tries the language key `GuideHelpText.Help_<n>` (`enUSHelpKey`):
    * en-US has only 1063, 1064 and 1065.
    * 1063 is `{Bartender}` text, so it is offered only while a Bartender (550) is active: `GetValueIfConditionsMet`
      fails otherwise.
  * Next comes the ladder (`helpRule`, IL order, `LegacyDialog.n` or `GuideHelpTextSpecific.Help_n`).
  * Above 1200 it wraps to 0.
* **Text.** `Line` is `none | legacy n | key k`, the source of `Main.npcChatText`. Substitution (`{PlayerName}` …) and
  word-wrapping are the caller's.

## What the capture fixes as inputs

* **Draw frame.** The Guide's draw frame is the desktop texture frame, **40 × 56** (`NPC_22.xnb` is 40 × 1456,
  `npcFrameCount[22]` is 26). The dedicated server never sizes `frame`, so the capture sets it on the Guide. The Old
  Man keeps the server's 0 × 0 frame and is never under the mouse.
* **Language.** It is set to en-US (`LanguageManager.SetLanguage(1)`), as on the desktop client. Without it, texts are
  keys and `HelpText` takes the key-missing path.
* **Help contexts.** Each sets inventory slots 10–12, stats, every world flag `HelpText` reads, the adamantite tier,
  and spawns NPCs (Merchant, Bartender, …). The contexts add up: spawned NPCs stay, which is why the later close talks
  see the last context's hard-mode world. The replay builds `HelpPlayer` / `HelpWorld` from the recorded values
  (`hctx` lines), not from the script's intent.

  | context | cycle (helpText values in one wrap) |
  | --- | --- |
  | fresh (42) | 1–6, 11, 41–43, 51–55, 61–64, 67, 73, 74, 77, 79, 84, 85, 201, 208–213, 215, 216, 1000–1002, 1050, 1051, 1064, 1065 |
  | early (37) | 1–6, 21, 22, 62–64, 67, 73, 74, 77, 79, 83–85, 102, 103, 201, 202, 207–216, 1002, 1053, 1064, 1065 |
  | hardmode (37) | 1–6, 31, 32, 62, 63, 65–71, 73–79, 83, 205, 207, 215, 1061–1065, 1144, 1146, 1154, 1159 |
  | evil (40) | 1–6, 11, 42, 43, 62, 63, 67, 73, 74, 77, 79, 83–85, 100–102, 201, 202, 204, 207–213, 215, 216, 1002, 1054, 1055, 1063–1065 |
  | mech (38) | 1–6, 31, 32, 62, 63, 66–76, 78–80, 83, 203, 205, 207, 215, 1063–1065, 1143, 1149, 1151, 1153, 1154, 1159 |
  | late (37) | 1–6, 11, 62, 63, 66–71, 73–76, 78–80, 83, 203, 205–207, 215, 1063–1065, 1143, 1154–1156, 1158, 1159 |

## Negative controls (`negative-control.txt`)

| control | result |
| --- | --- |
| Guide frame width 38 | 1187 / 1191 (mouse-x and mouse-y edges) |
| one extra `Main.rand` draw before `GetChat` | 781 / 1191 |
| another stream (seed + 1) | 722 / 1191 |
| Bartender key 1063 never offered | 875 / 1191 |
| no `dropItemCheck` on opening (`noThrow` stays 4) | 784 / 1191 |
| module: reach region one pixel wider | 1159 / 1191 (reach-x probes; the close happens at update 75 instead of 59) |
| module: reach region one tile shorter on top | 1175 / 1191 |
| module: Help rule 55 without its Merchant gate | 681 / 1191 |
| module: opening line `176 − r` instead of `174 + r` | 966 / 1191 |
| module: Help wraps above 1150 | 963 / 1191 |

The one-pixel-narrower reach mutant is **equivalent** on this fixture (see `reachRegion`), so it is not used.

## Boundaries

* **Not transcribed (`unsupported`).** The step reports these and changes nothing:
  * smart interact and gamepad;
  * the hover shapes of types 87–92, 677, 695 and 696;
  * the Elder Slime (685);
  * `GetChat` for any NPC other than the Guide;
  * a pending conditional dialogue;
  * the Guide's special event texts (graveyard, party, rain, windy day, storm): these draw through
    `Language.SelectRandom`.
* **Transcribed but not exercised:**
  * the night, blood moon, lantern, eclipse and slime rain lines;
  * Chatter_1 (no Tax Collector in the fixture);
  * a chest or tile entity anchor holding the close;
  * `playerInventory` open while a chat opens;
  * Help ladder values 81, 82, 1052, 1056–1060, 1140–1142, 1145, 1147, 1148, 1150, 1152 and 1157. Their conditions
    did not hold in any context; the other 83 of the 100 ladder values fired.
* **Caller's part:**
  * calling `hover` where `DrawMouseOver` calls `HoverOverNPCs`, with the gates of `DrawMouseOver` itself;
  * resetting `HoveringOverAnNPC` / `npcChatRelease` from input;
  * the hover tooltip;
  * `IngameUIWindows.CloseAll`;
  * the rest of `dropItemCheck`;
  * sounds, portrait hop, bestiary chat registration (`RegisterChatStartWith`), achievement 20 and shopping settings
    in `SetTalkNPC`;
  * text substitution and the panel.
* **Language.** `enUSHelpKey` is en-US only. Another language may carry other `GuideHelpText.Help_<n>` keys.
* **Close sample.** It moves the player left. The right edge is covered by the hover sweeps, which use the same
  `reachRegion`.

## Host changes and an incident

* **Patched host copy.** The host runs a **private copy** of `TerrariaServer.exe` (`probe/host/…/TerrariaServer.exe`,
  sha256 `4a180ed5…0048`). `Main.LoadNPC` is turned into `nop × 38 + ret` (`probe/tools/patch_loadnpc.py`), because
  `HoverOverNPCs` asks for NPC textures the server does not have. That method only requests textures.
* **New host op.** `Probe.exe` gained op 85 `REGSETFVAL` (`probe/tools/build_host.py`), which writes a field from the
  last call's return value. The capture uses it to set the Guide's `frame` rectangle.
* **Incident: one byte of the installed `TerrariaServer.exe` was overwritten, then restored.** The first patch run
  wrote one byte through the host's symlink into the **installed** Steam
  `Terraria.app/Contents/Resources/TerrariaServer.exe`.
  * **What changed:** file offset 0x139503, `0x7E` → `0x2A`.
  * **Restore:** I put the original byte back immediately. The sha256 is again
    `513d8295dcfd79b509ce4775ca2c725ab676ce2ccb135154a08070539a1d1eaa`, the value recorded in earlier workspaces'
    `il.SHA256SUMS`, and every later run re-checked it.
  * **Still changed:** the file's modification time is now Nov 17 18:06 (it was Nov 12 18:05).
  * **Prevention:** the symlink was replaced by the private copy. `patch_loadnpc.py` now refuses symlinks and any path
    inside `steamapps`. `capture.sh` compares the Steam assemblies' hashes before and after.
  * **If you want to clear the timestamp:** Steam's "Verify integrity of game files" will re-check the file.

## Files

* `capture.sh`, `replay.sh`, `build.sh`, `disasm.sh` (+ `il.SHA256SUMS`), `SHA256SUMS`.
* `results.txt`, `negative-control.txt` (+ `mutant/<name>/mutation.diff`).
* `cases/guide.txt` (from `probe/guide_tolean.py`) and `replay/GuideDialogue.lean`.
* `probe/guide_capture.py`, `probe/guide_tolean.py` and `probe/tools/`:
  * `patch_loadnpc.py`;
  * `extract_lang.py`, which copies the en-US json from `Terraria.exe` into `probe/work/lang`;
  * `build_host.py`.
* `probe/il-desktop/`, `probe/il-server/`: the IL read. The files that also exist in `../../original-forest-dialogue/`
  are identical to it.
* `probe/work/gd.json` (the raw capture), `gd.log`, `real-saves-check.txt`.
