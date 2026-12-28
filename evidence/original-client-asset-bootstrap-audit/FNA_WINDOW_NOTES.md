# 真desktop的无GPU窗口后端：仅只读建议

源码来自本机同一原件 `Terraria.app/Contents/Resources/FNA.dll`：
SHA256 `46d201f59ce6c3827414b2c2c5141c218acabda605b02e564d73ca2efb2a3171`。
mana_heat确认实际host的原FNA来源/hash相同，版本26.3.0。该DLL同时含SDL2/SDL3后端。

首次dump `fna-cil-9zyjrhad` 只取CreateWindow，因而只看到了SDL2方法并错误推断后端。
该判断已撤回；不能套SDL2偏移到当前host。补齐的原CIL在 `fna-cil-49cc_oi2/`。

## 真实选择与入口

- FNAPlatform.cctor IL0055读取环境 `FNA_PLATFORM_BACKEND`；只有等于SDL2才选SDL2，否则SDL3。
- 默认SDL3分支cctor IL0927调用SDL3_FNAPlatform.ProgramInit；0954 HookFNA3D。
- Game.ctor IL00fe第一次触FNAPlatform静态字段，会触发此cctor。异常栈显示Game ctor0xfe
  并不说明它已经执行CreateWindow，也不说明FNA文件不同。
- Game ctor在托管Services/Content/Components/Time等初始化后，0131调用CreateWindow委托，
  之后马上读Window.Handle给Mouse/Touch/TextInput；返回nullWindow不是有效方案。
- CreateWindow委托是Public Static InitOnly；普通反射替换readonly委托不应假定可行。

SDL3.ProgramInit完整250行有SDL_Init，没有直接FNA3D_PrepareWindowAttributes调用。
实际SDL3.CreateWindow在0006调用FNA3D_PrepareWindowAttributes，把结果OR入基础flags1544；
011a调用SDL_CreateWindow，成功后构造原FNAWindow。SDL2同名方法偏移不同。

## 供mana_heat审查的最小候选

若最新native首差确实在CreateWindow的GPU driver/window flags，可仅在**私有FNA平台backend**
声明无GPU窗口能力：保留真实SDL dummy非GL隐藏窗口和FNAWindow构造，不附加GL/Vulkan等
GPU窗口属性；保留Game/Main/Player/NPC等游戏CIL。不得以跳过Game/Main构造代替托管初始化。
这只是候选，**本专项未实现、未执行验证**；应先按最新trace区分SDL库缺失、ProgramInit、
HookFNA3D、CreateWindow/PrepareWindowAttributes和后续真实GraphicsDevice依赖。

不建议仅凭异常文字猜一个返回0/false补丁。任何backend seam须写进data头并保存改动前后
完整FNA CIL/原件hash，限制在无GPU资源服务；不能据此宣称正常桌面/窗口/渲染验收完成。

本专项没有GUI、SDL窗口创建或网络操作；这里只有Cecil只读反汇编。实际desktop.rename-host
的进展与后续seam由mana_heat/Root继续记录。
