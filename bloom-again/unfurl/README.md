# 第二次开花 · 同枝

[![同枝](Preview.jpg)](Bloom%20Again.png)

[16 位全幅](Bloom%20Again.png) · [《初光》](First%20Light.png) · [《花背》](Involucre.png) · [Blender 工程](Bloom%20Again.blend)

## 花背

[![花梗和两层总苞片的侧逆光近景](Involucre.jpg)](Involucre.png)

花背最下面那一圈，是一根花梗开始向四周展开的地方。这里的体积很小，轮廓却很重要。光沿着花梗上来，在一片向外折的薄边上停住，再从后面一片浅色的苞片里透出来。

在 Blender 5.3.1 中打开工程。顶栏的场景菜单提供三个视角。按 F12 渲染当前场景，数字键盘 0 切换相机视角。三台相机共用同一枝花、窗台、雨窗和灯光，取景与合成器各自独立。13 张贴图已打包。

| 场景 | 16 位 sRGB PNG | 光圈 | 对焦距离 | 最高采样数 |
| --- | --- | --- | --- | --- |
| Bloom, Again · 第二次开花 | 3584 × 4096 | f/4.35 | 72.35 cm | 320 |
| First Light · 初光 | 2048 × 2048 | f/12.6 | 72.16 cm | 264 |
| Involucre · 花背 | 1920 × 1600 | f/17.2 | 33.91 cm | 236 |

全幅沿用[《同枝》上一版](../afterlight/)的 74.76 mm 镜头、焦点、AgX 和 1.5° 太阳。《初光》在同一机位缩小感光范围，移轴取景。《花背》从下方绕到花茎的另一侧，取景宽度约 24.6 毫米。近景均由 Cycles 单独渲染，镜头参数见 [lenses.py](studio/lenses.py)。

## 05c 组里有什么

在大纲视图展开 `05c   |   The other shoot`。新花外面一片片绿色的结构叫总苞片，中央承托小花的部分叫花托。形态参考了 [DETenaglia 的硫华菊花背照片](https://www.missouriplants.com/Cosmos_sulphureus_page.html)、[《深圳植物志》的硫磺菊条目](https://www.iplant.cn/fsz/info/Cosmos%20sulphureus) 和 [World Flora Online 的形态描述](https://www.worldfloraonline.org/taxon/wfo-0000030713)。模型里，八片外苞比内层更窄，尖端向外翻。内层薄一些，呈黄绿色，沿着花瓣根部向上长。

| 模型部位 | 对象名 | 原生雕刻笔数 | 平均模型厚度 |
| --- | --- | ---: | ---: |
| 花梗上端与花托 | Lateral shoot | 19 | 连续的实心模型 |
| 8 片外层总苞片 | Guard 1–8 | 56 | 0.075 mm |
| 8 片内层总苞片 | Veil 1–8 | 72 | 0.062 mm |
| 8 片舌状花 | Uncurling 1–8 | 112 | 0.115 mm |

厚度是根据薄边和折叠处的光影作的建模估计，表中数值由模型前后表面的顶点间距算出。花头朝镜头方向转了 29°，还能看到部分未开的管状花。开度、色素分布与散射距离均有艺术调整。

## 初光

[![新花整体近景](First%20Light.jpg)](First%20Light.png)

## 雕刻和材质如何配合

1. [profiles.py](studio/profiles.py) 建立二十五块起始曲面。花梗顶部与花托共用一圈圈连续的网格，外层总苞的根部沿着纵向棱线分布。
2. [carve.py](studio/carve.py) 在 Blender 后台启动 Sculpt Mode，调用原生笔刷。用 Grab 翻动边缘，用 Draw 提起主筋，用 Crease Sharp 压入侧沟，再用 Smooth 收掉过硬的折线。新花共 259 笔，每一笔都记录了有位移的顶点。老花等部位原有的 200 笔另计。
3. [flower.py](studio/flower.py) 将位移从工作坐标转回场景，减弱根部变形，按部位保留约 92% 到 96% 的位移。[skins.py](studio/skins.py) 最后才建立正反面和薄边。若先加厚再雕，紧卷的边角更容易翻折。选中花瓣或苞片，用电子表格编辑器的顶点域可以查看 `Thickness (mm)`。
4. [tissue.py](studio/tissue.py) 用沿生长方向的 UV 控制叶脉、色斑与粗糙度。外苞在脊线附近有紫褐色，内层在边缘渐薄。苞片和花瓣都用实体表面与 Random Walk 次表面散射，投影由同一份几何体产生。[hairs.py](studio/hairs.py) 把稀疏的锥形细毛放在雕完的表面。
5. [verify.py](studio/verify.py) 核对笔触与位移记录、三台相机、封装贴图和窗扇开合。另检查两朵花的十六片舌状花和十六片新总苞片的厚度、闭合性、自交与相互穿插，并确认每片新花组织的根部都接触花托。

工程内的文本 04 和 05 记录了这一轮的雕刻统计和脚本。外部还有[笔触路径与压力记录](studio/paths.json.gz)、[每个部位的位移和笔数](studio/passes.json)与[顶点位移数组](studio/offsets.npz)。默认重建使用归档的位移，最终形变已写入网格，可以接着雕刻。本机用干净的后台会话重新跑过 259 笔，笔数与各部位的统计一致。原生笔刷会有浮点误差，本次重跑的最大位移差小于 0.000001 毫米。

窗玻璃、杯子与老墙仍采用[上一版的处理方式](../afterlight/README.md)。新花在杯口上方，原有杯壁与水面的两张局部折光图保持不变。花枝在墙上的阴影由 Cycles 重新投射。

## 后台复现

以下命令在本目录执行，使用 macOS 的 Blender。渲染脚本会写入同名 PNG，追加 `--output "$PWD/Study.png"` 可另存。

```zsh
../petals/studio/blender --disable-autoexec "$PWD/Bloom Again.blend" -P "$PWD/studio/verify.py"
../petals/studio/blender --disable-autoexec "$PWD/Bloom Again.blend" -P "$PWD/studio/render.py" --
../petals/studio/blender --disable-autoexec "$PWD/Bloom Again.blend" -P "$PWD/studio/render.py" -- --close
../petals/studio/blender --disable-autoexec "$PWD/Bloom Again.blend" -P "$PWD/studio/render.py" -- --base
```

要在完整仓库里重建工程，已有归档位移时只需下面的第二条命令。第一条会在全新的 Blender 后台会话中重新雕刻并覆盖笔触记录，依赖当前 Blender 的默认视口和 Essentials 笔刷。第二条从上一版读取场景，覆盖本目录的工程。已有手工修改时请另存。

```zsh
../petals/studio/blender --disable-autoexec -P "$PWD/studio/carve.py"
../petals/studio/blender --disable-autoexec "$PWD/../afterlight/Bloom Again.blend" -P "$PWD/studio/flower.py" -- --save
```
