# Angry Bones 的同刻门地形接口

`OriginalAngryBones.update world players rng enemy` 参数保持兼容。新增结果：

```lean
Step.tileEdits : Array OriginalDoor.TileEdit
Step.doorSounds : Array OriginalDoor.Sound

TileEdit.x : Nat
TileEdit.y : Nat
TileEdit.tile : OriginalWorld.Tile

Sound.typeId : Int -- 0 = Dig，8 = DoorOpen
Sound.x : Int     -- 像素坐标
Sound.y : Int
Sound.style : Int -- 当前为 1

OriginalDoor.applyGrid : Grid → Array TileEdit → Grid
OriginalDoor.applyTerrain : Terrain → Array TileEdit → Except String Terrain
```

NPC 自己已经先 `applyGrid` 再执行液体检测和移动碰撞。共享槽循环每得到一个成功 Step，就把同一组 edits 应用到循环中的 world.grid；后续槽、town/critter/loot 等读取同一新地形。循环结束后 Session 对真实 Terrain 应用累积 edits，且要在投射物阶段前完成。不可直到全轮 NPC 完成后才刷新后续槽使用的 Grid。

敲门每六十个 grounded door 分支触发一次，ai2 归零、ai1 加 5 再加 6 并夹到十，vx = -0.5 * direction。先 `KillTile(fail=true)` 的 Dig，再 OpenDoor 成功音效。锁住的蜥蜴门由 CheckTileBreakability 提前拒绝，连 Dig 都没有。失败将 ai3 设为六十；成功后该门六格是 type 11，保留左右打开方向、三行和样式图集坐标。离地，或前向 grounded 且已无障碍物时，清掉 ai1/ai2。Step.ambientSound 仍是原有 Skeleton 音效，不能重复消耗 RNG。

门的六格 frame 是实际修改，随 TileEdit 一起持久化。原版失败敲门会 `SquareTileFrame(x,y,true)`，成功打开后还对左上角 `(left-1, top-1)` 至 `(left+2, top+2)` 调用 `TileFrame(reset=false)`。当前 Tile 不保存 full-block frameNumber，独立模块不伪造普通砖石的随机变体；调用者应使现有帧缓存重新计算开门邻域。独立回放严格比较门帧，并比较所有检查格的类型、形状、液体、墙、paint、actuation；邻近普通砖石 frame 缓存另记为限制。

初步范围为完整、上下为普通 full-solid 锚点的三格 type 10 门，空 swing 空间；固体/家具/虚化但仍 active 的格会挡住打开。锁门拒绝。植物、挂件和滴落物占据 swing 时，以及损坏门和世界边缘返回明确边界；高门 388 尚未实现。未覆盖这些分支时不能按“完整门系统”报告。

接口与独立验证已完成。动态验收结论、生产轨迹的实际范围及音效后端限制见 [REPORT.md](REPORT.md)。
