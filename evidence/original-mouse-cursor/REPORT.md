# 普通鼠标指针：desktop Terraria1.4.5.8

独立手写 `OriginalMouseCursor`，复用既有Clock与ForestChatLayout的FNA sprite helper。
真正原方法为 `Main.DrawThickCursor(false)`，把返回offset传给完整`Main.DrawCursor(offset,false)`。
本专项只写新模块与本目录，Root拥有共享接线/原native指针替换与GUI验收。

## 默认与配置依据

真实Main静态初始化执行读回：mouseColor packed4284429055，即RGBA255/50/95/255；
MouseBorderColor packed1077952576，即RGBA64/64/64/64；cursorColor White；
cursorAlpha0、direction1、scale0。完整cctor在0054..0059构造64四通道边框，
1dcd..1ddb构造255/50/95主鼠标色，1de0..1de5赋White初始缓存颜色。

LoadSettings IL0590..067c读取MouseColor字典的RGB与MouseBorderColor字典的RGBA，
只对存在的键改对应通道，缺键保留上述静态值。版本<=162的旧配置另在0967..09ff，
只有ThickMouseEdges=true才迁移PackedColor与旧MouseColorR/G/B。SaveSettings写回字典。
本次没有读取用户真实config或运行完整LoadSettings；默认依据为真实cctor执行加完整配置CIL。
因此默认不能猜成white/opaque black。

`ThickMouse`完整getter是 `MouseBorderColor != Color.Transparent`，不是alpha>0。
四条边框sprites按下、右、上、左，offset+2、origin2、scale×1.1，返回offset2。
无边框时offset0。之后shadow→foreground都是Cursor_0：阴影在(mouse+offset)+One，
RGB×.2/A×.5截断、scale×1.1；主色在mouse+offset、正常scale。原版F32顺序保留。

CursorColor的RGB是mouseColor×更新后alpha截断；A=255*(alpha*.3+.7)截断，
不读取mouseColor.A。颜色是缓存，仅原CursorColor调用更新；本模块colorFromClock不推进
clock，draw不重算color。初始White与alpha0现算出的颜色不同，不能混淆。

## 真实完整方法与连续对照

最终 `pointer-b6qbb_v6/native.json` / `replay.log`：

- **768对完整DrawThickCursor+DrawCursor、3680条真实FNA Sprite**。
  每条实际texture对象身份、13个Single字段rawbits、RGBA/effects、顺序与数量通过。
- 512个声明矩阵/门控调用：4scale（0/.98/1.1/1.234567）、5鼠标点（含负值与
  16777217/-16777217以检验conv.r4和加法顺序）、4种cursorColor、6种边框色。
  边框含默认64色、Transparent、Black、128/1alpha、RGB非0/A0；另32个menu/grab/dead/UI组合。
- 240行连续clock：每行0/1/3更新和0/1/2draw，独立携带Clock及cachedColor，
  合计253次完整CursorColor、256对draw。中途改变mouseColor（含alpha23/0），
  零更新不改变缓存颜色，重复draw不推进时钟或颜色。
- 全部draw前后、clock行前后均对照完整56项UnifiedRandom表及游标，保持种子42。
  不喂入原版逐帧clock/color答案。输入矩阵均由探针事前声明。

执行的是物理私有desktop程序集中的**未替换完整**DrawThickCursor、DrawCursor、CursorColor，
无CIL片段代替；Main静态构造执行，Main实例为不调用构造的声明宿主，Player是真实构造，
ParticleSystem_OverCursor为真实构造的默认空renderer。原DrawCursor真实调用其Draw，零粒子。
dead/UI导致的smart字段清理实际执行，但模块只交付所请求的普通sprite投影。

FNA沿用先前已验证的记录版私有副本：仅抑制GPU flush/scissor，保留实际SpriteBatch.Draw
到PushSprite/SpriteInfo的逻辑。两个Texture2D无GPU占位对象尺寸来自原版XNB；记录用
SpriteInfo.textureHash反查真实Texture对象，不用输入硬填texture答案。素材仅只读解析。
这不是完整GPU/真实窗口像素/全DrawInterface_36 Begin/End或全局UI矩阵验收。

## 编译负控

正式模块8-job build通过。20个生产源码变异各成功编译，再被相同native记录运行期检出：
默认white鼠标、opaque black边框、初始颜色提前派生、错误mouse alpha、RGB不脉动、
用scale算alpha、round替代截断、边框仅查alpha、漏边框、origin错误、边框顺序错误、
漏thick offset、边框scale错误、shadow RGB/A/位置错误、主色scale、主色阴影层序、
错误边框texture、世界画面误用sun抓取隐藏。见mutation-results.json与各compile/replay日志。

首个探针编译因FNA没有Color(uint)构造而失败，capture-first.log保留；修为原PackedValue
属性初始化后成功，未把编译失败算负控。首个成功r2sidxe9为较小矩阵，最终扩展为b6qbb_v6。

## 安装/范围

每次前后守护Terraria.exe、TerrariaServer.exe、FNA.dll SHA，最终完全相同。
desktop源SHA `d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0`。
运行物理私有副本，sandbox禁止读真实Terraria存档，写入限私有run，使用dummy SDL。
没有GUI、Git、网络、用户存档或原安装修改；没有分发原版资源。

仅普通非smart keyboardmouse、非rainbow、无活动cursor粒子与override，UI空间已知，
gamepad/housing/完整UI缩放矩阵/其它UI侧作用未实现。关联字段的只读审计见CALLER_FIELDS。
本模块正式接线与GUI结果由Root报告，不借本次FNA参数通过宣称试玩包已验收。

```sh
lake build Lean4Terria.OriginalMouseCursor
lake env lean --run .lake/original-mouse-cursor/Replay.lean .lake/original-mouse-cursor/pointer-b6qbb_v6/native.json
python3 .lake/original-mouse-cursor/mutations.py .lake/original-mouse-cursor/pointer-b6qbb_v6/native.json
python3 .lake/original-mouse-cursor/capture.py
```

capture新建run；mutations拒绝覆盖已有私有目录，重跑须另设路径。source-sha256.json绑定源码与证据。
