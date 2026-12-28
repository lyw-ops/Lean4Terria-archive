# Lean4Terria 验证资料

[主仓库](https://github.com/lyw-ops/Lean4Terria)于 2026 年 12 月 28 日暂停开发。这里收录原先保存在 `.lake/` 中的自写验证工具、用例、历史源码副本和报告。两个仓库共享快照标签 `pause-2026-12-28`。

## 查找资料

- [按模块查报告和接口](INDEX.md)，或先读[阶段目标](evidence/root-brain/MILESTONE-M1.md)、[进度表](evidence/root-brain/STATUS.md)和[复核记录](evidence/root-brain/ASSIGNMENTS.md)。
- [验证流程](evidence/root-brain/LEAFKIT.md)对应 [LeafKit 源码](evidence/leafkit/)。[清单快照](evidence/registry/)对应主仓库中的 [registry 脚本](https://github.com/lyw-ops/Lean4Terria/tree/pause-2026-12-28/scripts/registry)。
- 例如，[Gnome 模块](evidence/original-gnome/)中保留了分阶段的检查点、比较工具和复核记录，可以对照主仓库中的 [Lean 文件](https://github.com/lyw-ops/Lean4Terria/blob/pause-2026-12-28/Lean4Terria/OriginalGnome/Ai.lean)阅读。

## 使用边界

`evidence/` 内保留了原工作目录的相对层级。不同实验可能有同名文件、过期快照和为检查测试有效性而故意改错的负控版本。开发时以主仓库为准。旧工具中有改写和清理文件的脚本，阅读后再在隔离的工作副本中使用。

这里不分发游戏安装文件、游戏素材、个人存档、第三方工具链、编译产物、完整的原始逐帧数据和本机会话配置。部分本机路径、会话编号和无关的运维记录已移除。历史报告引用的原始文件和旧校验值可能不再适用，复测需重新采集。报告中的结论仅对应各自记录的实验条件。

[SHA256SUMS](SHA256SUMS) 覆盖本次发布的全部 `evidence/` 文件。在仓库根目录可运行 `shasum -a 256 -c --quiet SHA256SUMS` 核验文件。

## 许可

本项目作者拥有权利的原创代码与文档采用 [MIT 许可证](LICENSE)。授权范围不包括 Terraria 的程序、素材、商标、第三方依赖和权属尚未明确的部分。涉及原版实现的转译与摘录，仅对其中作者有权授权的独立贡献适用 MIT。
