# Guide / Old Man chat panel layout, vanilla 1.4.5.8 desktop

This round measures the live chat panel of the Guide (Close / Help / Crafting, plus Housing or Happiness) and the Old
Man (Close by day, Close / Curse at night). It covers:

* the two background slices, the portrait, the text lines, the button boxes;
* hover and click;
* two viewports and two UI scales.

The geometry is not measured from screenshots. The real `NPCChatPanel.Draw` runs headless in the private Mono host, and
FNA's own `SpriteBatch` records every `Draw` call.

The Lean module is `Lean4Terria/OriginalForestChatLayout.lean`, a pure function from inputs to the sprite list and the
hover/click result, plus `OriginalForestChatLayout/Fonts.lean` (glyph data generated from the read-only XNB fonts).
Wiring it into `OriginalDesktop` and `State` is left to the root thread. The new crafting-grid UI is out of scope.

## Results

| check | result |
| --- | --- |
| every captured draw, all queued sprites compared field by field (texture, source, destination, origin, rotation, depth, colour, effects) | **749 / 749 draws, 356,443 / 356,443 sprites, bit for bit** |
| button labels (`_interactions[k].GetText()`) vs `guideButtons` / `oldManButtons` | 749 / 749 |
| hovered button (`_lastHovered`) along a 6-px sweep of every button row, 3 viewport / scale settings × 4 NPC states | 628 / 628 |
| button row edges (box top − 1, top, bottom − 1, bottom) | 42 / 42 |
| `player.mouseInterface` inside the panel off the buttons, and outside it | 12 / 12 and 12 / 12 |
| clicks (fresh left press): Close, Help, Crafting (Guide), Close, Curse (Old Man), incl. the vanilla `Interact` effect | 18 / 18 |
| held button (no fresh press): hover only, no click | 8 / 8 |
| mouse away (29 configurations: texts of 1 – 4 lines, 5 Help lines, portrait hop frames 0 / 1 / 40 / 79 / 80 / 119 / 120, `mouseTextColor` 190 / 223, "!" pulse at 3 times) | 29 / 29 |
| `MeasureString` (Mouse_Text and Item_Stack) and `CreateWrappedText(460)` on 644 texts: every en-US LegacyDialog / LegacyInterface / Guide text, labels, names, and constructed texts that reach hard breaks, space runs, control characters and newlines | **644 / 644** and **644 / 644** (327 wrap to several lines) |
| negative controls | 12 / 12 detected |
| full re-capture (`./capture.sh`) | both case files reproduced byte for byte |

Rerun:
* `./replay.sh` builds privately and writes `results.txt`.
* `./replay.sh --mutant` writes `negative-control.txt`.
* `./capture.sh` re-captures, guards the binaries, and checks Steam and the saves (about 36 s).
* `./capture.sh --replay` regenerates the case files only.
* `./disasm.sh` writes `il.SHA256SUMS`.
* `lean --run replay/ChatLayout.lean --mutant geometry cases/chat.txt` prints `geometry.txt`.

## Layout (UI units; screen = UI × UIScale)

| | 1120 × 704, UIScale 1 | 1920 × 1080, UIScale 0.79 | 1120 × 704, UIScale 0.79 |
| --- | --- | --- | --- |
| UI screen (`SetZoom_UI`) | 1120 × 704 | 2430 × 1367 | 1417 × 891 |
| panel (`x = uiWidth / 2 − 250`, `y = 100`, 500 wide) | (310, 100) | (965, 100) | (458, 100) |
| panel height | `30 + 30·lines + 30·buttonLines + max(0, 2·(buttonLines − 1))`: 90 (1 line), 120 (2), 150 (3) | same | same |
| text lines | `(x + 20, y + 20 + 30·i)`, wrapped at 460 px, at most 10 lines | | |
| portrait | window 112 × 112 and image 200 × 200, both centred on `(x − 62, y + 62)`; name (Item_Stack) centred 57 px lower | | |
| buttons | start `(x + 30, y + height − 22·buttonLines + max(0, 2·(buttonLines − 1)) − 4)`, boxes 22 high, width `(int)(MeasureString(label).X · 0.9)` (shrunk above 260), 30 px apart, 4 per row | | |

* **Button boxes.** At 1120 × 704 / scale 1 with a 1-line text: Close (340, 164, 37), Help (407, 164, 30), Crafting
  (467, 164, 58), Housing (555, 164, 56) or " Happiness" (555, 164, 76). The Old Man at night has Close (340, 194, 37) and
  Curse (407, 194, 41). See `geometry.txt` for every configuration.
* **Background.** `Images/Chat_Back` (500 × 500), colour (200, 200, 200, 200). The panel's height − 30 px comes from the
  texture's top, and its bottom 30 px from the texture's own bottom 30 px.
* **Text.**
  * Colour `v = (mouseTextColor·2 + 255) / 3` in all four channels.
  * Four shadows in `MultiplyRGBA(colour, Black)` = (0, 0, 0, v), 2 px left / right / up / down, then the text.
  * One sprite per glyph (ReLogic `InternalDrawFast`):
    * The first glyph of a line has its left bearing clamped to ≥ 0.
    * Each glyph is drawn at the pen position plus its cropping offset.
    * The pen then advances by width + right bearing.
* **Buttons.**
  * Drawn word by word: `ChatManager.DrawColorCodedString` splits the label at `\n`, `:` and spaces, and applies the
    origin `(0, height·0.45)` to each word.
  * Colour (mtc, (int)(mtc / 1.1), mtc / 2, mtc). Shadows black, or brown when hovered.
  * Scale 0.9, or 1.2 when hovered; a hovered label also shifts left by `(int)(0.3·width·0.5)`.
  * The Housing button adds the "!" icon (`Images/UI/UI_quickicon1` 6 × 16, origin (3, 12)) 8 px after the label. Its
    alpha pulses with `sin(2π·(GlobalTimeWrappedHourly mod 1))`; its rotation is multiplied by 0.
  * A quirk the Lean keeps: the en-US label of the Happiness button is `" Happiness"` with a leading space, so it starts
    one space width further right.
* **Portrait.**
  * `Main.npcChatPortraitFrameCounter < 120` (after `DoNPCPortraitHop` resets it to 0) adds the hop:
    `y += −56·0.25·(1 − EaseOutBounce(min(c, 80) / 80))`.
  * Every draw counts the frame counter up.
  * Help, Housing and Happiness clicks hop the portrait.
* **Hover and click.**
  * Hover is `Rectangle.Contains` of the box on the UI-scaled mouse.
  * A click needs `mouseLeft && mouseLeftRelease`. It consumes `mouseLeftRelease` and runs `Interact` in the same draw
    (`Output.clicked`; the caller performs it).
  * The mouse over the panel or over a button sets `player.mouseInterface`.
  * A hover change plays sound 12; that is the caller's.

## UI scale

`PlayerInput.SetZoom_UI` runs before the interface layer:
* it multiplies the backbuffer size and the mouse by `1f / Main.UIScale` and truncates;
* the batch draws with `Main.UIScaleMatrix = scale(UIScale)`.

`Main.UIScale`'s setter clamps the wanted scale to `UIScaleMax = max(1, min(width / 800, height / 600))`:
* At 1120 × 704 the maximum is 1.173.
* Your shipped `config.json` asks for `"UIScale": 0.79`, which is below the maximum and so is used as is.
* The default is 1.

So with your config the panel is 395 screen px wide, centred, its top at 79 px. `uiScaleUsed` and `uiCoordinate`
expose this.

## Fonts

| asset | used for | line spacing | spacing | default |
| --- | --- | --- | --- | --- |
| `Fonts/Mouse_Text` | text, buttons | 29 | 0 | `*` |
| `Fonts/Item_Stack` | the portrait name | 24 | 0 | `*` |

Both are ReLogic `DynamicSpriteFont`s with 159 pages and 38,636 glyphs; page textures range from 16 × 16 to 256 × 512.
`Fonts.lean` embeds the 1,662 glyphs below U+0530 and in U+2000–U+21FF, and the code-point ranges of the whole font:
* A character the font lacks uses `*`, as ReLogic does.
* A character the font has but the table lacks is an error, not a guess.

Wrapping is ReLogic's `WrappedTextBuilder`, in the non-Chinese rules:
* Chunks are runs of spaces or of other characters.
* A space run that does not fit is dropped.
* A chunk wider than a line is broken per character with a `-`.
* Characters below 32 other than `\n` are skipped.

## How the original was run (and the seams)

The host is the dedicated-server build in a private copy. It has no GPU, no `Main.Assets`, and no client start-up. The
chat path was run for real with these seams:

* **SpriteBatch.** An uninitialized FNA `SpriteBatch` with `beginCalled = true`, `sortMode = Texture` and empty arrays.
  FNA's real `Draw` overloads and `PushSprite` run and store each sprite in `spriteInfos`. Nothing is flushed; the panel
  never calls `End` with portrait mode 0.
* **Textures.** Stand-in `Texture2D`s: uninitialized, with `Width` / `Height` from the XNB and the asset path in
  `GraphicsResource.Tag`. `Texture.set_Name` needs FNA3D, so the path cannot go there.
* **Fonts.** The real `DynamicSpriteFont` constructor, `FontPage` constructor and `SetPages`, fed the XNB's spacing,
  line spacing, default character and every page's glyph / padding / character / kerning lists, which is what
  `DynamicSpriteFontReader.Read` does.
* **Assets.** `Main.Assets` is an uninitialized ReLogic `AssetRepository` whose `_assets` holds loaded stand-in assets
  under the keys ReLogic's own `AssetPathHelper.CleanPath` produced. Every other request goes to the absent loaders and
  fails. That is how the Housing "!" icon and the crafting grid surfaced as dependencies.
* **Asset fields.** `TextureAssets.ChatBack` / `NpcPortraitBackground` and `FontAssets.MouseText` / `ItemStack` are set
  as `AssetInitializer` would set them.
* **Client start-up step.** `UILinksInitializer.Load` (gamepad link points used by `SetPosition`) was added. Nothing
  else from the client start-up is needed here.
* **Crafting click.** With `CraftingGridControl = 0` the click would open `NewCraftingUI`, which cannot be built on the
  server, so the capture runs with 1. The click's own effects are the same under both settings (`InGuideCraftMenu`,
  `playerInventory`, `npcChatText = ""`); only the grid window, out of scope here, differs.
* **Portrait.** `DialoguePortraitPreference = 0`, the default and your config. The Guide's and Old Man's
  `NPCPortraitSelector`s each hold a shimmer entry and a plain entry. The plain one is chosen; the portrait images are
  200 × 200.

Inputs that are fixtures:
* seed-42 world, Guide "Levi" in slot 1, Old Man in slot 0;
* chat texts from `NPC.GetChat` on a seeded `Main.rand` and from `Main.HelpText`;
* `mouseTextColor`, the frame counter and `GlobalTimeWrappedHourly`, set per draw.

## Negative controls (`negative-control.txt`)

| control | chat draws | measure |
| --- | --- | --- |
| UI scale ignored (replay) | 296 / 749 | |
| wrap width 470 | 369 / 749 | |
| hovered buttons at 1.1 | 481 / 749 | |
| text shadow spread 3 | 0 / 749 | |
| portrait 1 px right | 0 / 749 | |
| portrait hop 0.3 instead of 0.25 | 747 / 749 | |
| no left-bearing clamp at line start | 749 / 749 | MeasureString 629 / 644 |
| buttons 31 px apart | 180 / 749 | |
| "!" pulse amplitude 0.4 | 746 / 749 | |
| no hyphen at hard breaks | 749 / 749 | wrap 641 / 644 |
| an overflowing space run kept | 749 / 749 | wrap 601 / 644 |
| click without a fresh press | 741 / 749 | |

## Gaps

* **Not run headless:**
  * `NewCraftingUI` (the crafting grid, later work);
  * portrait modes 1 / 2 (live NPC portraits use `SpriteBatch.End/Begin` and a scissor);
  * the corner item (`npcChatCornerItem > 0`, after Housing / Happiness);
  * coins on buttons;
  * the IME composition string and caret (sign editing only).
* **Not transcribed:**
  * rich-text tags (`[…]`; such a text is refused);
  * Chinese line breaking;
  * gamepad;
  * `DrawBorderStringFourWay` (non-talk text);
  * the Housing / Happiness click effects;
  * the hover sound;
  * other NPCs' buttons;
  * remix-world day / night.
* **Pixel output.** Only `SpriteBatch` parameters are compared; the GPU blending of a real frame is not.
* **Viewports.** Checked at 1120 × 704 and 1920 × 1080, at UIScale 1 and 0.79. Other sizes go through the same
  formulas.

## Binaries, saves and Steam

* **Private host files.** `probe/host/…/TerrariaServer.exe` (with `Main.LoadNPC` stubbed), `Probe.exe` and the
  extracted `ReLogic.dll` are private regular files.
* **Guards.** Before writing, `probe/tools/private_binary.py` refuses:
  * symbolic links, and a target with a linked parent inside the probe;
  * a target with more than one hard link;
  * a target sharing a device and inode with any file of the Steam install;
  * a resolved path outside `probe/`.

  It also checks the installed `Terraria.exe` / `TerrariaServer.exe` against the vanilla hashes recorded independently
  in earlier workspaces (`d52c7ea7…03e0` / `513d8295…1eaa`), before and after every capture.
* **Host ops added.** `Probe.exe` gained ops 87–94: `NEWOBJ`, `STASH` / `UNSTASH`, `LISTADD`, `REGSETFSLOT`,
  `ARRSETSLOT`, `UNINITREG`, `SBDUMP`, plus `CALLM` argument kinds `slot` and `char`.
* **Files touched.** The Steam install, the real saves (0 files changed), permissions and windows were not touched; no
  desktop window was opened.

## Files

* `capture.sh`, `replay.sh`, `build.sh`, `disasm.sh` (+ `il.SHA256SUMS`), `SHA256SUMS`.
* `results.txt`, `negative-control.txt` (+ `mutant/*/mutation.diff`), `geometry.txt`.
* `cases/chat.txt` (`probe/cl_tolean.py`), `cases/measure.txt` (`probe/cl_measure_tolean.py`), `replay/ChatLayout.lean`.
* `probe/`:
  * `cl_capture.py`, `cl_measure.py`, `cl_portraits.py`, `cllib.py`, `cl_summary.py`, `gen_fonts.py`;
  * `tools/xnb.py`, `tools/private_binary.py`, `tools/build_host.py`;
  * `il-desktop/`, `il-relogic/`, `il-fna/`;
  * `work/cl.json`, `clm.json`, `portraits.txt`, `private-binaries.txt`, `real-saves-check.txt`.

  The rest of `probe/` is the crafting / dialogue harness it was copied from.
