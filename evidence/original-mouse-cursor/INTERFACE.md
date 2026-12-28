# 普通键鼠指针：稳定接口

正式 `Lean4Terria/OriginalMouseCursor.lean`，namespace
`Lean4Terria.OriginalMouseCursor`。只写新模块/本私有目录；Root 拥有
Session/Desktop/native/真实 Cursor layer 接线。

```lean
defaultMouseColor : OriginalForestChatLayout.Color --255,50,95,255
defaultBorderColor : OriginalForestChatLayout.Color --64,64,64,64
initialCursorColor : OriginalForestChatLayout.Color --White

colorFromClock : OriginalCursorItemIcon.Clock → Color → Color
draw : Textures → Input → Array OriginalForestChatLayout.Sprite
drawThick : Textures → Input → ThickOutput --offset,sprites
drawCursor : Textures → Input → (Float32 × Float32) → Array Sprite
```

`Textures` 的 cursorWidth/Height 默认14×14，borderWidth/Height默认18×18；
原版XNB实读与SHA在assets.json，对应 `Images/UI/Cursor_0` / `Cursor_11`。
生产仍须从用户本机原版资源加载；不分发探针的无GPUTexture占位对象。

`Input`：

- mouseX/mouseY：此 UI layer 的当前 Main 鼠标坐标。
- cursorScale：既有共享 Clock.scale，不能固定1。
- cursorColor：真实缓存颜色，初始 White。
- borderColor：真实配置颜色，默认64/64/64/64；整个packed color为0才关闭边框。
- gameMenu/alreadyGrabbingSunOrMoon：同时true时两个方法都不画。

## 同一时钟、缓存颜色

不另造或推进时钟。Root 每次实际UI update先更新既有 `Clock`，然后用
`colorFromClock updatedClock configuredMouseColor` 更新**缓存颜色**。普通主色计算：
RGB各为 `(byte)(float32(mouseChannel)*alpha)`；A为
`(byte)(255f*(alpha*.3f+.7f))`，完全不读 mouseColor.A。

初始 Clock alpha0/dir1/scale0，**但初始 cursorColor=White**。不能用初始alpha0
现算颜色代替。中途修改mouseColor后，如果还没有执行CursorColor，draw依然用旧缓存；
零update/重复draw不重算颜色或推进clock。该差异已用连续240行对照。

## 原版普通 sprite 顺序

1. 厚边框：仅border.packed!=0时，Cursor_11依次在
   `mouse+(2,3),(3,2),(2,1),(1,2)`，origin `(2,2)`，scale=`cursorScale*1.1f`。
   返回 offset `(2,2)`；关闭边框时返回 `(0,0)`。
2. Cursor_0阴影：位置 `(float32(mouse)+offset)+One`；RGB各×.2截断，A×.5截断；
   origin0，scale=`cursorScale*1.1f`。
3. Cursor_0主色：位置 `float32(mouse)+offset`；原cursorColor；origin0、scale=cursorScale。

每次浮点加法/乘法保持原顺序，特别不能先用整数把mouse+3合并。
alpha0但RGB非0的border依然触发四条draw和offset2；不是只按alpha判断。

普通 dead/mouseInterface/cameraTracking 会在原方法清smart状态，但不会隐藏这两条
普通指针sprite；本模块仅交付所请求的sprite投影，不接管smart字段副作用。
空的默认ParticleSystem_OverCursor仍由原DrawCursor真实调用；本模块返回其零粒子sprite投影。

放到真实 `Vanilla: Cursor`（index37）位置：此前MouseText34可能清mouseItem/type/Enabled；
随后MouseItem39、MouseOver40、InteractIcon41。Root须停用native旧末尾近似指针，
避免重复绘制；本专项未改旧FFI或共享caller。相关hover缓存的精确写入阶段见CALLER_FIELDS。

## 证据与边界

最终 `pointer-b6qbb_v6/native.json`：768对完整原版DrawThickCursor/DrawCursor，
3680条真实FNA Sprite，253次完整CursorColor。所有texture身份、13个Single字段rawbits、
RGBA/effects、顺序、offset和完整56项RNG表/游标一致。20个生产源码变异均成功编译且检出。

仅普通键鼠、非smart、非rainbow、cursorOverride=-1、空overCursor粒子；
gamepad、housing、UI全局缩放/真实窗口像素、其它cursorOverride和活动cursor粒子待Root后续验收。
本专项没有完整DrawInterface_36的GPU/Begin/End运行或GUI检查。
