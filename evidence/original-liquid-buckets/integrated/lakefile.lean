import Lake
open Lake DSL

package bucketSessionReplay

lean_lib Lean4Terria where
  srcDir := "../../.."
  roots := #[`Lean4Terria.OriginalSession]
  globs := #[.one `Lean4Terria.OriginalBankMining,
    .one `Lean4Terria.OriginalBanks,
    .one `Lean4Terria.OriginalChestMining,
    .one `Lean4Terria.OriginalChests,
    .one `Lean4Terria.OriginalCollision,
    .one `Lean4Terria.OriginalCrafting,
    .one `Lean4Terria.OriginalItemSorting,
    .one `Lean4Terria.OriginalItemSorting.Data,
    .one `Lean4Terria.OriginalItemStats,
    .one `Lean4Terria.OriginalItemUse,
    .one `Lean4Terria.OriginalItems,
    .one `Lean4Terria.OriginalLiquid,
    .one `Lean4Terria.OriginalLiquid.Core,
    .one `Lean4Terria.OriginalLiquid.Frame,
    .one `Lean4Terria.OriginalLiquid.Kill,
    .one `Lean4Terria.OriginalLiquid.Load,
    .one `Lean4Terria.OriginalLiquid.Objects,
    .one `Lean4Terria.OriginalLiquid.Piles,
    .one `Lean4Terria.OriginalLiquid.Plants,
    .one `Lean4Terria.OriginalLiquid.Tree,
    .one `Lean4Terria.OriginalLiquidBuckets,
    .one `Lean4Terria.OriginalMining,
    .one `Lean4Terria.OriginalPlacement,
    .one `Lean4Terria.OriginalPlayerCollision,
    .one `Lean4Terria.OriginalPlayerLiquidHealth,
    .one `Lean4Terria.OriginalPlayerMovement,
    .one `Lean4Terria.OriginalPlayerWet,
    .one `Lean4Terria.OriginalWorldItemLiquid,
    .one `Lean4Terria.OriginalRecipeCatalog,
    .one `Lean4Terria.OriginalRecipeCatalog.Data,
    .one `Lean4Terria.OriginalRecipeCatalog.CraftData,
    .one `Lean4Terria.OriginalRecipeCraft,
    .one `Lean4Terria.OriginalSession,
    .one `Lean4Terria.OriginalSpawn,
    .one `Lean4Terria.OriginalStorage,
    .one `Lean4Terria.OriginalTileRules,
    .one `Lean4Terria.OriginalTree,
    .one `Lean4Terria.OriginalWorld,
    .one `Lean4Terria.UnifiedRandom]

@[default_target]
lean_exe «bucket-session-check» where
  root := `CheckSession
