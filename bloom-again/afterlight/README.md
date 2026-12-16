# 第二次开花 · 同枝

雨把一朵花压低了。

我把它留在水里，又等来一朵。

[![《第二次开花 · 同枝》](Preview.jpg)](Bloom%20Again.png)

[全幅 16 位原图](Bloom%20Again.png) · [近景《初光》](First%20Light.png) · [Blender 工程](Bloom%20Again.blend)

## 同一根茎上的两个时刻

左下角有一片落瓣。顺着杯里的茎往上，第一对叶子中间分出两根花梗。一根折了回来，花瓣尖上还挂着雨水。另一根迎着刚漏进来的光，才摊开一瓣。

我把最亮的一小段花瓣留给后开的那朵。它还没有占满这束光。窗玻璃里保留边柜和书的倒影，收起了台灯。右侧墙面留出一块不被花影填满的旧灰泥。

## 镜头与光

作品使用 Blender 5.3.1 和 Cycles。打开工程，按 F12 可重渲全幅。13 张贴图都已打包。工程从[花瓣与窗扇版](../petals/)重新布置，保留[上一版](../camera/)的全幅和 iPhone 文件。

| 画面 | 16 位 sRGB PNG | 镜头 | 光圈 | 对焦距离 |
| --- | --- | --- | --- | --- |
| 同枝 | 3584 × 4096 | 74.76 mm | f/4.35 | 72.35 cm |
| 初光 | 2048 × 2048 | 同机位，缩小取景范围重渲 | f/9.5 | 72.36 cm |

- **焦平面**　先试了 f/2.8 对焦老花和 f/4 对焦杯口。最后把侧枝朝相机移近，使两朵花的花托中心沿镜头轴线只差约 3.1 毫米。全幅的焦点落在老花的花心和新花的前瓣之间。焦外由 Cycles 产生。
- **光影**　Sunbreak 的角直径为 1.5°。窗外两片只参与投影的遮光片模拟远处树隙。影子由同一枝花遮住太阳形成。太阳与相机所见角度不同，花影的弯度、瓣间重叠和正面轮廓因此有差别。
- **墙面**　把剥落漆层的纹理和对应网格起伏一起横移约 18 毫米，避开细茎影。单独减浅起皮处的凹凸，保留了底层灰泥、翘边和墙脚的潮痕。
- **杯子**　[光路脚本](studio/lighting.py)用杯壁、水面和周围遮挡物的三角面重新追踪 5400 万条局部光路。墙面和木板上的额外光能分别保存在 [return.exr](studio/maps/return.exr) 与 [board.exr](studio/maps/board.exr)，通过表面材质加入，强度按画面调过。计算范围集中在杯子附近，远处遮光片和雨窗的细小折射没有进入这两张图。改动杯子、窗扇或光源后要重算焦散。
- **合成**　沿用 AgX 与 Medium High Contrast。关闭全局锐化，减轻边角压暗。Fog Glow 的阈值 1.56、强度 0.109，保留少量暖色 Bloom。色散为 0.002。颗粒在成像后加入。具体参数见 [compose.py](studio/compose.py) 的 photography 函数。

## 初光

[![《初光》](First%20Light.jpg)](First%20Light.png)

硫华菊（*Cosmos sulphureus*）同一株上能看到不同开放阶段的花序，形态可参考[新加坡滨海湾花园的记录](https://www.gardensbythebay.com.sg/en/learn-with-us/explore-resources/whats-blooming/cosmos.html)。花梗、两层总苞片和舌状花尖端的齿形参考了[《深圳植物志》的硫磺菊条目](https://www.iplant.cn/fsz/info/Cosmos%20sulphureus)。

老花沿用[上版的雕刻网格和材质](../petals/studio/README.md)。新花在 05c 组，[bud.py](studio/bud.py) 用曲面分别构造八片展开程度不同的舌状花，内外总苞片、未开的管状花、花托和花梗可以分开调整。侧枝与原花共用 `Move   •   Cosmos` 控制器。

两朵花都有正反面和闭合薄边。八片舌状花的平均模型厚度，老花约 0.148 毫米，新花约 0.120 毫米。厚度、卷曲程度、颜色和散射参数含有艺术估计。新花采用程序建模，工程里记录的 200 笔原生雕刻属于上一版的花、落瓣和叶子。两朵花共用同一种次表面散射方法。投影没有单独的透明度开关。

## 复现与检查

以下命令在本目录中运行，使用 macOS 上的 Blender。后台渲染会写入同名 PNG。如需另存，在第一条命令后加 `-- --output "$PWD/Study.png"`，或在第二条命令后加 `--output "$PWD/Study.png"`。近景的相机改动只在这次渲染中生效。

```zsh
../petals/studio/blender --disable-autoexec "$PWD/Bloom Again.blend" -P "$PWD/studio/render.py"
../petals/studio/blender --disable-autoexec "$PWD/Bloom Again.blend" -P "$PWD/studio/render.py" -- --close
../petals/studio/blender --disable-autoexec "$PWD/Bloom Again.blend" -P "$PWD/studio/verify.py"
```

[verify.py](studio/verify.py) 在完整仓库里核对打包贴图、花瓣厚度、边缘闭合、网格方向和侧枝连接。它会检查十六片舌状花的自交与相互穿插、对生叶片的相交情况，并调用[窗扇运动检查](../petals/studio/motion.py)测试 38 个开度。

**从上一版重建**　使用随工程给出的两张 EXR 只需执行下方最后一行。前两行在想要重新追踪这套布光时使用。脚本会重写本版的 EXR 或工程文件，手工调整过的文件请另存。

```zsh
clang++ -std=c++17 -O3 -ffast-math ../petals/studio/photons.cpp -o ../petals/studio/trace
../petals/studio/blender --disable-autoexec "$PWD/../petals/Bloom Again.blend" -P "$PWD/studio/lighting.py"
../petals/studio/blender --disable-autoexec "$PWD/../petals/Bloom Again.blend" -P "$PWD/studio/compose.py"
```

若已在本版移动杯子或调整太阳，先保存编辑过的工程，再用[局部光路重算脚本](../petals/studio/retrace.py)为它生成独立的副本。它沿用上版的接收面和投射方向限制。

```zsh
RAYS=54000000 ../petals/studio/blender --disable-autoexec "$PWD/Bloom Again.blend" -P "$PWD/../petals/studio/retrace.py"
```
