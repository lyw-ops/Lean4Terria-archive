# 世界箱与梳妆台重命名（Terraria 1.4.5.8 桌面版 Classic 单机）

Lean：[`Lean4Terria/OriginalStorageRename.lean`](../../../Lean4Terria/OriginalStorageRename.lean)；数据模块 [`OriginalStorageRename/Data.lean`](../../../Lean4Terria/OriginalStorageRename/Data.lean) 由 `gen_lean_data.py` 生成，勿手改。

## 测试条件

- 原版：本机 Steam 安装的 `TerrariaServer.exe`（sha256 `513d8295…1eaa`），只读。私有 Mono 宿主重建在 `harness/host/`，与前两轮的 `Probe.exe` 逐字节相同。
- 隔离：宿主进程的 `HOME` 和 `TMPDIR` 指向 `harness/home/`。存档写在 `harness/<name>.save/` 和 `harness/work/`。
- 世界：种子 42 只读副本 `harness/source/seed42_small.wld`（权限 444，sha256 `910d73d8…5652`），每次运行另行复制。
- 语言：en-US（`LanguageManager.Instance.SetLanguage(1)`）。
- 未改动：Steam 安装和 `~/Library/Application Support/Terraria` 中都没有比世界副本更新的文件（[isolation.txt](results/isolation.txt)）。
- 只新增了 `Lean4Terria/OriginalStorageRename.lean`、`Lean4Terria/OriginalStorageRename/` 和本目录。

## 阶段 A：文本规则与状态

### 原版路径（[IL](il/)）

**打开**

1. 箱子按钮 5 调用 `ChestUI.RenameChest`。
2. 未在编辑时执行 `IngameFancyUI.OpenVirtualKeyboard(2)`：
   - 播放音效 12；
   - `npcChatText = chest.name`；
   - 按左上格算出 `defaultChestName`（见下），名字为空时 `npcChatText` 取默认名；
   - `editChest = true`；
   - `clrInput()`；
   - 新建 `UIVirtualKeyboard(label "Enter new name:", npcChatText, …, context 2, allowEmpty false, maxLength 20)`。
3. 已在编辑时，按钮 5 显示为 Save，调用 `RenameChestSubmit`。
4. 个人存储（`player.chest < -1`）不显示按钮 5。

**每帧**（`UIVirtualKeyboard.DrawSelf`）

1. `editChest` 为假时，`Close(false)`（音效 11）。
2. 调用 `Main.GetInputText(Text, false)`。
3. 有回车时：`RenameChestSubmit` + `Close(false)`。提交读的是**上一帧**拷进 `npcChatText` 的文本，同一帧里回车之后输入的字符不计入。
4. 否则若 `player.chest < 0`，执行 `RenameChestCancel`，不关闭，继续下面的拷贝。下一帧因 `editChest` 为假而关闭。
5. 否则有 Esc 时执行 `TryEscapingMenu`：`Cancel()` 先放音效 11，再 `RenameChestCancel` + `Close(true)`。
6. 文本有变化时 `set_Text`，即 `TrimUserString(…, 20)`。
7. 最后执行 `CopyTextToChest`：`npcChatText = Text`。

**保存与取消**

- `RenameChestSubmit`：
  - 音效 12，`editChest = false`；
  - `player.chest < 0` 时直接返回；
  - `npcChatText == defaultChestName` 时改为空串；
  - 与 `chest.name` 不同时写入。
- `RenameChestCancel`：音效 12，`editChest = false`，`npcChatText = ""`，`blockKey = "Escape"`。
- 键盘按钮：
  - Save：音效 10，提交，`Close(true)`。提交事件收到的是 `Text.Trim()`，但箱子的处理器不用这个参数，读的是 `npcChatText`，所以首尾空格会保留。
  - Cancel：音效 11，取消，`Close(true)`。
- `Close(quiet)`：不安静时放音效 11；context 2 时重新打开背包。

**收尾**

- **走远**：`Player.Update` 先在 `HandleBeingInChestRange` 里把 `player.chest` 置为 −1，再在 IL_6e74 把 `editChest` 置假。下一帧 `DrawSelf` 用 `Close(false)` 关闭键盘。名字不保存，`npcChatText` 不清空。
- **换箱或再右键箱子/梳妆台**：`TileInteractionsUse`（IL_1cbc / IL_234c）先清空 `npcChatText`；正在编辑时再放音效 12、`editChest = false`。键盘在下一帧关闭。
- **打开设置菜单**：`IngameOptions.Open` 将 `editChest = false`、`npcChatText = ""`。
- **旧路径**：`Main.InputTextChest` 只在 `UIVirtualKeyboard.KeyboardContext != 2` 时运行。它是静态字段，第一次打开键盘后就一直为 2，所以桌面上实际不会走这条路径。

**桌面输入**（`Main.GetInputText`）

- 按住 Ctrl 且没按 Alt 时：
  - Z：清空；X：剪切；C 或 Insert：复制；V：粘贴（`PasteTextIn`，即剪贴板 `Value`）。
  - 这一帧排队的字符全部丢弃。
  - Ctrl 只认 Keys 162/163（左右 Control），macOS 的 Command 不算。
- 否则：
  - Shift+Delete 剪切，Shift+Insert 粘贴。
  - 非 Windows 平台上，Esc 也从按键状态读取。
  - 排队字符逐个处理：13 记为回车，27 记为 Esc，其余 `≥ 32 且 ≠ 127` 的追加到文本。
- 排队字符来自 `<ClientInitialize>b__1221_1`：IME 每提交一个 UTF-16 码元就排一项，每帧最多 100 项。中文、日文、韩文和 ISO 字符以单个码元到达；emoji 以一对代理项连续到达。
- 退格：
  - 按下当帧删一次。
  - 按住时 `backSpaceRate` 从 7 起每帧减 0.05（float32），`backSpaceCount` 从 15 倒数，数到 0 时删一次，并用 `Math.Round`（四舍六入五成双）重设计数。
  - IME 正在组字时不删。
  - 删除前先用 `ChatManager.ParseMessage` 解析。若最后一个片段的 `DeleteWhole` 为真，就删除整个标签；否则 `TrimLastCharacter`，代理对一起删。
  - `DeleteWhole` 为真的标签：`[i:N]` 或 `[item:N]`，`Int32.TryParse` 成功且 `SetDefaults(N)` 的类型大于 0，即 N 在 −48…−1，或 1…6195 且不是 28 个无类型 ID；`[g|glyph|gx|gp|gn:N]` 且 N < 26。标签名不区分大小写。

### 默认标题的完整来源（[lang.json](data/lang.json)）

| 容器 | 标题 |
|---|---|
| 箱子 tile 21 | `Lang.chestType[frameX / 36]`，键 `LegacyChestType.0…53`，共 54 项 |
| tile 467 | `Lang.chestType2[frameX / 36]`，键 `LegacyChestType2.0…37`，共 38 项。**第 4 项例外**：语言表写的是 “Gold Chest”，游戏用的是物品 3988 的名字 “Dead Man's Chest” |
| 梳妆台 tile 88 | `Lang.dresserType[frameX / 54]`，键 `LegacyDresserType.0…64`，共 65 项 |
| 存钱罐 | `Lang.inter[32]` “Piggy Bank” |
| 保险箱 | `Lang.inter[33]` “Safe” |
| 护卫熔炉 | 物品 3813 “Defender's Forge” |
| 虚空保险库 | 物品 4076 “Void Vault” |

- `ChestUI.DrawName` 的显示顺序：编辑时显示 `npcChatText`，否则显示名字，名字为空时显示默认标题。
- 按钮文字：`Lang.inter[61]` Rename、`[47]` Save、`[63]` Cancel。
- 键盘文字：`UI.EnterNewName` “Enter new name:”、`UI.Save`、`UI.Cancel`。

### 验证方法

`harness/text_rules.py` 在原版里逐个调用原方法：

- `Utils.TrimUserString`。
- `Main.GetInputText`：设 `Main.dedServ = false`、`FocusHelper.IsSelectedApplication = true`，并按 IME 监听器的方式填入 `keyInt`、`keyString` 和 `keyCount`。代理项的单个半边在游戏里用 `Substring` 生成。
- 多帧输入按轮运行，下一轮的输入用原版自己上一轮的输出。
- 原版字符串里可能有孤立代理项，所以输出用 `get_Chars(i).GetHashCode()` 逐码元读出。
- `ChatManager.ParseMessage`：片段数、最后片段的 `DeleteWhole` 和 `TextOriginal`。
- `ChestUI.RenameChestSubmit` / `RenameChestCancel`。

`harness/wld_rename.py`：

- 用 `WorldGen.PlaceObject` 放下 tile 21 的 54 种、tile 467 的 38 种、tile 88 的 65 种，外加 3 个 tile 467 第 4 种，共 160 个容器。
- 读取左上格的 frame，用 `Chest.CreateChest` 登记，在游戏里读出对应的 `Lang` 项。
- 用 `RenameChestSubmit` 改名、`WorldFile.SaveWorld` 保存，再由新进程重开读名字。
- Lean 用 `OriginalWorld.decodeArchive` 读原版存档，给 160 个箱子改名后用 `Archive.encode` 写回。原版用新进程重开 Lean 写的文件。

### 结果（[check_text.log](results/check_text.log)）

| 项目 | 一致 |
|---|---|
| `TrimUserString`（ASCII、ISO、中日韩、emoji 落在第 18/19/20 位、ZWJ 家庭、国旗、组合字符、数学字母，以及 0/1/19/20/21/len−1/len 各种上限） | 123 + 盲测 80 |
| `GetInputText` + `set_Text`（ISO、中文 IME 分次提交、emoji 对、跨 20 边界、40 字一次提交、回车/Esc、同帧回车后续字、控制字符、127、NBSP、孤立高/低代理、标签文本） | 34 帧 + 盲测 401 帧 |
| `ParseMessage` / 退格（物品/字形标签、大小写、负 net ID −48/−49、无类型 ID、溢出、空白和正号、阿拉伯数字、转义括号、嵌套、未知标签） | 63 + 盲测 60 |
| `RenameChestSubmit` / `Cancel`（空名、旧名、默认名、带空格的默认名、20 字、emoji；`player.chest` 为 21/−1/−2/−3） | 44 + 盲测 30 |
| 上一轮梳妆台 8 组旧证据（打开、输入、动作、重开的名字） | 24 |
| 160 个容器的默认标题 | 160 |
| 原版改名 → 保存 → 新进程重开 → Lean 读出 | 160 |
| Lean 改名写回 → 原版新进程重开 | 160 |
| **合计** | **1,339/1,339** |

盲测种子 70317 和 70318 是在 Lean 冻结后才生成的（[冻结哈希](results/frozen_before_text_blind.sha256)）。

### 发现

- tile 467 第 4 种的默认标题不是语言表里的 “Gold Chest”。实测在这种箱子上输入 “Gold Chest” 会保存为 “Gold Chest”；输入 “Dead Man's Chest” 会清空名字。
- 带首尾空格的默认名（如 “Lesion Chest ”）不等于默认名，会原样保存。
- 回车与其他字符在同一帧到达时，`GetInputText` 仍会追加这些字符，但这一帧的提交用的是上一帧的文本。
- **孤立代理项**：两个原方法都会让它通过。实测把含孤立高代理项的名字存档时，`WorldFile.SaveChests` 的 `BinaryWriter` 抛出 `EncoderFallbackException`，世界存不了（[lone_surrogate_save.json](results/lone_surrogate_save.json)）。
  - 桌面上只有一帧排进超过 100 个码元，或输入法送出不成对的半边时，才会出现孤立代理项。
  - Lean 内部保留 UTF-16 码元，转成箱子名时把孤立代理项换成 U+FFFD。这是有意的差异。

### 技术缺口：完整打开键盘

- `IngameFancyUI.OpenVirtualKeyboard(2)` 在服务端构建中能执行到 IL_01c4，即默认名、`npcChatText` 和 `editChest` 已经设好。随后 `UIVirtualKeyboard..ctor` 在 IL_0088 抛出 `NullReferenceException`（[open_vk_gap.json](results/open_vk_gap.json)）。原因是专服的 `Main.Assets` 为空，构造函数要请求 `Images/UI/VK_Shift`，而 `UITextBox` / `UIPanel` 还需要字体和贴图。
- 因此以下两部分是按 IL 转写的：`DrawSelf` 把各原方法串起来的顺序，以及打开时的状态赋值。其中默认标题、去空格、提交和取消都已分别用原方法核对过。
- 完整客户端对照可以这样复现：
  1. 在加载了 `Main.Assets` 和 `FontAssets` 的客户端里，打开梳妆台 21，调用 `ChestUI.RenameChest()`。
  2. 每帧读 `Main.InGameUI.CurrentState` 的 `_textBox.Text`、`_keyboardContext`、`_editingChest`、`_keyState`，以及 `Main.npcChatText`、`Main.editChest`、`Main.inFancyUI`、`Main.blockKey` 和 `Chest.name`。
  3. 驱动 `Keyboard.GetState()` 的键位和 IME 回调。

证据快照：[evidence/text_rules/](evidence/text_rules/)。

## 阶段 B：原版桌面 UIVirtualKeyboard（context 2）

Lean：[`Lean4Terria/OriginalStorageRename/Keyboard.lean`](../../../Lean4Terria/OriginalStorageRename/Keyboard.lean)。这是纯布局与状态，`OriginalDesktop` 只需提供 `Death_Text` 的 `MeasureString`。

### 组件与布局（IL：[构造函数](il/UIVirtualKeyboard.compact.txt)、[布局引擎](il/UIElement.layout.compact.txt)、[文本面板](il/VK.layout2.compact.txt)）

- 坐标为 UI 单位：屏幕是 `(0, 0, OriginalScreenSize / UIScale)`，绘制时乘 `Main.UIScaleMatrix`，鼠标为 `Main.MouseScreen`。
- 布局按 `UIElement.Recalculate` 的 float32 公式计算：
  - `X = Left.Pixels + Left.Precent·parentW + parentX`；
  - `W = Clamp(Width, Min, Max)`，先取上限再取下限，`MaxWidth` 默认为父宽 100%；
  - 再加 `parentW·HAlign − W·HAlign`；
  - 内框减去 padding。
- **桌面（无手柄提示，`SettingsForUI.ShowGamepadHints` 为假）**，显示 `outerLayer2`：
  - 标签 “Enter new name:”：UIText，0.75，大字体，宽 516，Top 229；
  - 文本框：UITextBox，0.78，大字体，宽 516，Top 260，padding 12，**高 48.96**。名义高度是 37，但 `MinHeight = 32·0.78 + 24`。
  - 两个无底板的大字按钮，各宽 40%，HAlign 0.5：“Save” Top 50，“Cancel” Top 114，高 60。银色、缩放 0.72；悬停时变白、放大到 0.85，并放音效 12。
  - 第一次以桌面模式绘制时，标签和文本框下移 50。
- **手柄提示**，显示 `outerLayer1`：
  - 外层宽 540（516 + 8 + 16），Top 270，高 266。键区面板宽 100%，高 225，padding 12。
  - 键：宽 `48w + 4(w−1)`，高 37，Left 为 50% + `(52x − 258)`，Top 为 `41y`。
  - 键排（10 × 4，`_keyList[y·10 + x]`）：
    - 小写：`1234567890qwertyuiopasdfghjkl'zxcvbnm,.?`
    - Shift：大写
    - 符号：``1234567890!@#$%^&*()-_+=/\{}[]<>;:"`|~£¥``
  - 第 5 行：Shift（0）、@%（1）、Space（2–7，宽 6）、Backspace（8–9，宽 2）。Enter 和 Restore 只用于告示牌。
  - 底部两个小面板：Save 在右下（HAlign 1, VAlign 1），Cancel 在左下，各宽 40%，高 37，字号 0.4。
- **第一帧**：构造时 `OffsetDown = 9999`，第一次绘制时整块停在下方 9999 处，文本框隐藏；第二帧回到原位。
- **文本框过宽**：文本框外宽大于屏幕时 HAlign 改为 1（`DrawSelf`），会伸出屏幕左边缘。例如 800×600、UIScale 2 时，20 个 W 的框在 x = −201.2。
- **点击**：在 `UIElement.GetElementAt` 命中的最深元素上按下；松开时仍在该元素的 `(int)` 矩形内才触发 `LeftClick`，并向父元素冒泡（图标归属其按钮）。悬停在最深元素变化时触发 `MouseOut` / `MouseOver`，同样冒泡。

1920×1080、UIScale 1 时原版算出的位置（[ui_layout.json](results/ui_layout.json)）：

| 元素 | 桌面 | 手柄提示 |
|---|---|---|
| 标签 | (702, 229, 516, 37) | (702, 179, 516, 37) |
| 文本框 | (702, 260, 516, 48.96) | (702, 210, 516, 48.96) |
| Save | (852, 320, 216, 60) | (1014, 499, 216, 37) |
| Cancel | (852, 384, 216, 60) | (690, 499, 216, 37) |
| 键 `1`（key0） | — | (702, 282, 48, 37) |
| Space | — | (806, 446, 308, 37) |
| Backspace / 图标 | — | (1118, 446, 100, 37) / (1141, 451.5, 54, 26) |

### 键盘、鼠标与手柄触发

| 输入 | 原版路径 | 效果 |
|---|---|---|
| 打字 / IME 提交 | `GetInputText` 字符队列 | 追加到末尾，截到 20 |
| Enter | 字符 13 | 提交（用上一帧文本），`Close(false)`；音效 12、11 |
| Esc | 字符 27；非 Windows 还读按键状态 | `Cancel()`；音效 11、12 |
| Backspace（按住重复） | 按键状态 | 见阶段 A |
| Ctrl+Z / X / C / V，Ctrl+Insert，Shift+Delete / Insert | 按键状态 | 清空 / 剪切 / 复制 / 粘贴；Command 键不算 |
| 鼠标点 Save / Cancel | `b__49_14` / `b__49_17` | 音效 10 或 11，然后提交或取消，`Close(true)` |
| 鼠标点屏幕键（手柄提示） | `TypeText` / `PressSpace` / `b__49_18` / Shift `b__49_2` / @% `b__49_5` | 音效 12 |
| 手柄 A（MouseLeft） | 当前链接点 | 等同点击 |
| 手柄 LB（MouseRight） | `FancyUISpecialInstructions` → `BackSpace` | 提示 “Backspace”（`Lang.menu[236]`） |
| 手柄 RB（SmartCursor） | → `Write(" ")` | 提示 “Space”（`[238]`） |
| 手柄 LT（HotbarMinus） | → `CycleSymbols` | 0→2→1→0，无音效；提示 “abc / ABC / !@#”（`[235]`） |
| 手柄 RT（HotbarPlus） | → `Submit`（`CanSubmit` 时） | 提示 “Submit”（`[237]`） |
| 手柄 B / Y（Inventory） | `FancyExit`，`BackButtonCommand 6` → `Cancel` | 取消 |

- 手柄键位取自默认配置 “Redigit's Pick” 和 “Custom”（都用 preset 1）的 `InputMode.XBoxGamepadUI`（[Reset 字符串](il/PlayerInput.Reset.strings.txt)）。预设和模式的对应关系是从原始 switch 跳转表解码出来的，没有按代码块顺序猜测。
- **手柄链接点**（`SetupGamepadPoints`）：
  - 3000 = Cancel，向上到 3042（Shift），向右到 3001；
  - 3001 = Save，向上到 3051，向左到 3000；
  - `3002 + i` = `_keyList[i]` 的中心。左右在行内跳过同一个键并在行尾回绕；第 5 行向下时，列 < 5 到 3000，否则到 3001。
  - Lean 的 `linkPoints` 给出完整的图。

### 原版资源（[assets.json](data/assets.json)，用 CAB 封装 LZX 帧后由系统 libarchive 解出）

| 资源 | 内容 |
|---|---|
| `Images/UI/VK_Shift.xnb` | 26 × 26，缩放 0.85 居中 |
| `Images/UI/VK_Backspace.xnb` | 54 × 26，缩放 0.92 居中 |
| `Images/UI/PanelBackground.xnb` / `PanelBorder.xnb` | 28 × 28，所有面板，角 12 |
| `Fonts/Death_Text.xnb` | 全部大字：行距 72，字距 0，默认字符 `*`，159 页 38,636 字形（含中日韩）。另导出全部字形的字距表 [font_death_text.json](data/font_death_text.json) |
| `Sounds/Menu_Tick.xnb` / `Menu_Open.xnb` / `Menu_Close.xnb` | 音效 12 / 10 / 11 |

- 颜色：键 (63, 82, 151)×0.7，悬停 (73, 94, 171)×0.85，Shift/@% 激活 (93, 114, 191)，键区 (23, 33, 69)×0.7，键边框 (89, 116, 213)×0.7。
- `MeasureString` 逐 UTF-16 码元计算：首字的左间距不小于 0；之后每字加字距和前一字的右间距；最后的右间距不小于 0。项目 C 端的 `terraria_font_width` 是立即加右间距、末尾不取下限，两者对右间距为负的末字结果不同，接入时请留意。

### 验证方法与结果（[check_keyboard.log](results/check_keyboard.log)）

- 专服没有客户端资源，不能直接构造 `UIVirtualKeyboard`，所以另建了一个私有宿主变体 `harness/host_ui`，原 `host` 不变。它新增两种反射操作（设置 float 字段、设置 `StyleDimension` 字段），并允许把 `Main.CurrentInputTextTakerOverride` 作为调用参数。
- 在原版中用普通 `UIElement` / `UIState` 按构造函数的 IL 搭出同样的树（外层替身大小为 `OriginalScreenSize / UIScale`）：
  - 文本面板的最小尺寸按 `UITextPanel.SetText` 用 `Death_Text` 字距算出；
  - 图片尺寸取自 XNB；
  - 文本框对齐按 `DrawSelf` 的规则，用原版第一次 `Recalculate` 的宽度判断。
- 再由**原版** `UIElement.Recalculate` 计算，用 `GetDimensions()` 读回 float 位。Python 端从 IL 独立转写这棵树，不读 Lean 代码。
- 46 种配置：10 种屏幕和 UIScale（0.6–2.0，含 800×600@2 窄屏）、桌面和手柄、停放帧和正常帧、5 种文本（空、Chest、20 个 W、中文、emoji）、3 种键态、悬停与否。
- 结果：**46/46 配置、1,357/1,357 个元素的外框和内框逐位一致**，其中 4 个配置走了文本框右对齐。Lean 的 `MeasureString` 与 Python 转写对全部文本一致。
- 反向对照：UIScale 加 0.001 后 0/46 一致。

**仍是转写、没有原版运行的部分**：命中测试与点击冒泡（`GetElementAt` 需要 `Vector2` 参数，宿主不支持）、手柄链接图、触发映射和颜色。这些都只依赖上面已核对的矩形和 IL 中的常量。字形绘制和光标位置公式按 `UITextPanel.TextDrawPosition` / `UITextBox.DrawSelf` 转写。完整客户端对照的调用与字段见阶段 A 的技术缺口一节；布局部分在客户端里可以直接读每个子元素的 `GetDimensions()`。

## 内容缺口汇总

| 原版方法 | 缺口 | 可复现的调用与字段 |
|---|---|---|
| `UIVirtualKeyboard..ctor` / `IngameFancyUI.OpenVirtualKeyboard(2)` | 专服 `Main.Assets` 为空，IL_0088 处 NRE | 客户端里调用 `ChestUI.RenameChest()`，读 `Main.InGameUI.CurrentState` 的 `_textBox.Text`、`_keyState`、`outerLayer1/2.GetDimensions()`，以及 `Main.npcChatText`、`editChest`、`inFancyUI`、`blockKey` |
| `UIVirtualKeyboard.DrawSelf` 的完整一帧 | 同上；当前由各原方法分别核对后按 IL 串联 | 客户端逐帧驱动 `Keyboard.GetState()` 与 IME 回调 `<ClientInitialize>b__1221_1` |
| `Main.GetInputText` 的 Ctrl/Shift 组合与按住退格 | 需要 FNA `KeyboardState`；当前只核对了字符队列 | 设置 `Main.inputText` / `oldInputText`（KeyboardState）和 `backSpaceRate` / `backSpaceCount` |
| `UIElement.GetElementAt` / 手柄 `UILinkPointNavigator` | 宿主不能传 `Vector2`，也没有 UILinkPoint 页 | `GetElementAt(new Vector2(x, y))`，以及 `UILinkPointNavigator.Points[3000…3051]` |
| `WorldFile.SaveChests` 遇到孤立代理项 | 原版抛异常；Lean 有意改为 U+FFFD | 见 [lone_surrogate_save.json](results/lone_surrogate_save.json) |
| 非 en-US 语言 | 默认标题和按钮文字只导出了 en-US | 用 `SetLanguage(n)` 重跑 `probe_lang.py` |

证据快照：[evidence/keyboard/](evidence/keyboard/)。
