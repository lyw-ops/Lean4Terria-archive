# 共享模块调用建议（尚未改动任何共享模块）

`Lean4Terria/OriginalLiquid/` 只读取了 `OriginalWorld`、`OriginalTileRules`、`UnifiedRandom`，并参照了 `OriginalTree`、`OriginalItems` 的已验证规则，没有改动任何共享模块。以下是正式入口接入时的精确调用建议，修改由主 Codex 决定。

## 1. 液体回合产生的掉落物：`OriginalItems`

液体杀死植物、树、藤蔓时，原版在 `UpdateLiquid` 内（液体随机流）调用 `Item.NewItem`，速度的两次抽取当场发生。`OriginalLiquid` 已经按原版时刻抽好，并记入 `State.drops : Array PendingDrop`，其中 `drawX ∈ [-30, 31)`、`drawY ∈ [-40, -15)`。

建议在 `OriginalItems` 新增一个不抽随机数的版本。`spawnStackAt` 改为先抽两次再调用它，现有行为不变：

```lean
def placeDrawnStack (items : WorldItems) (position : Vector) (stack : Stack) (drawX drawY : Int) : WorldItems :=
  -- spawnStackAt 的主体去掉两次 rng.next：velocity := ⟨single drawX * 0.1, single drawY * 0.1⟩，其余（空槽、上限 400、最旧替换）不变
```

Session 每帧在 `liq.tickFrame` 之后调用：

```lean
let (drops, liq) := liq.takeDrops
let items := drops.foldl (fun items d =>
  OriginalItems.placeDrawnStack items ⟨single (d.x.toNat * 16 : Nat), single (d.y.toNat * 16 : Nat)⟩
    (.ofItem d.item.toUInt16 d.stack) d.drawX d.drawY) items
```

位置与 `spawnStack` 一致：以格为中心的 16 × 16 碰撞盒，左上角为格坐标 × 16。

## 2. 液体回合生成的小动物：`liq.takeSpawns`



原版按 `Player.FindClosest` 取最近玩家的以下状态，Session 每帧应从本地玩家填入（`objectHooks env`）：

- `heldAxe`：所选物品的 `Item.axe`。树被液体烧毁时 `KillTile_GetTreeDrops` 用它判定额外木材，与是否在挥斧无关；手持铜斧时为 7。
- `luck`：`Player.luck`。
- `flowerBoots`、`graveyard`（`ZoneGraveyard`）。
- `seedWeapon`：背包里有吹管 281 或吹枪 986。
- `cordage`。

## 4. `OriginalTree`：抽出共用的树木规则

`OriginalLiquid/Tree.lean` 照抄了 `OriginalTree` 的 `check`、`treeGround`、`canCut`、`leftBranch`、`rightBranch` 和掉落顺序，因为 `OriginalTree.fell` 直接在 `Terrain` / `WorldItems` 上运行，而且把斧力固定为铜斧 7。建议：

1. 把这些纯规则移到一个共享模块，参数是读格函数 `getTile : Int → Int → Tile`，`OriginalTree` 和 `OriginalLiquid.Tree` 共用同一份；
2. 在 `addDrops` 中增加 `axe : Nat` 参数，`OriginalTree` 传 `copperAxePower`，液体传 `env.heldAxe`。两边已分别与原版逐位核对（砍树 85/85 掉落；岩浆烧树 `lava_meadow` 第 56、62 刻），合并后需要重跑两套对照。

## 5. 挖掘、放置与液体：`OriginalMining` / Session

- 原版挖掘和放置发生在玩家更新阶段，即 `SwapRandom("UpdatePlayers")` 内。它们最后的 `SquareTileFrame` 会通过 `TileFrame` 让液体入队，并触发植物、藤蔓、树、碎石堆的检查和连锁 `KillTile`，这些抽取都来自玩家流。
- 建议 Session 在 `OriginalMining` 写完 RLE 后调用 `liq.adoptEditWithRandom (fun t => 编辑) [(x, y)] playerRng`，并采用返回的 `playerRng`。`edit_plant_vines` 夹具已核对：挖去草块后上方植物死亡、下方 7 格藤蔓依次掉落，玩家流抽取 10 次，下方积水入队，与原版一致。
- 交接中“上方物件因重新取帧出现的次生掉落仍待接入”可以复用这条路径。植物、藤蔓、树和大碎石堆的检查已在 `objectHooks` 里。钟乳石和石笋（165）、小碎石（185）、多格家具的破坏还没有移植，调用时会记入 `unsupported`。
- 被挖格自身的 `KillTile`（粒子、掉落、诱饵）仍由 `OriginalMining` 负责，`adoptEdit` 不重复计算。

## 6. `OriginalFraming`

液体侧会改变以下格的贴图帧或类型：树的重新取帧、睡莲移动、187→186 碎石堆、植物和藤蔓的类型转换，以及岩浆把草烧成土或泥。`takeChanges` 返回的 `Change` 列表正好是这些格。建议 Session 对其中 `before.id`、`before.frame` 与 `after` 不同的格及其邻格调用 `OriginalFraming` 的重新取帧。液体模块只维护帧号，不负责贴图。
