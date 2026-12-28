# Finding for Root and the spawn / luck session — one extra SpawnNPC draw in update 1 at the surface

Not a luck difference. Captures: `.lake/original-player-death-client/run-luck_bone_torch-qyxszbe5`,
`run-luck_bone_torch_horseshoe-jnza7wlt`, `run-luck_ice_torch-oellaz00` (desktop `Terraria.exe`
`d52c7ea7…`, real client, audio on). The player stands in a closed dirt box at the world spawn
(tile 2102, 307, surface 323), no NPCs (`actors = []`), holding a torch item.

- `start SpawnNPC stream` is equal.
- Update 1: original cursor 2, session 1. Every later update both draw one; the session stays one
  behind for all 72 updates (`death-runtime/probe/run-luck_*-survey.log`, survey driver: every other
  comparison passes, luck and torch luck included).
- The same with luck 0 (Ice Torch, clamped) and luck 0.1 / 0.15 (Bone Torch, with a horseshoe):
  independent of luck.

So in the first update at this spot the original's natural spawner takes one draw more than
`OriginalForestSpawn` does. I did not look into `OriginalForestSpawn.lean` (not mine). The dungeon
fixture captures do not show it.
