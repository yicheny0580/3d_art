# 第二次开花 · Bloom, Again

[![第二次开花 · Mitsuba 3](Preview.jpg)](Bloom%20Again.png)

[Mitsuba 3 主图](Bloom%20Again.png) · [Cycles 版](Bloom%20Again%20-%20Cycles.png) · [水彩版](Bloom%20Again%20-%20Watercolor.png) · [Blender 工程](Bloom%20Again.blend)

## Mitsuba 3 主图

新花薄薄的花瓣上，能看到另一片花瓣投下的影子。杯中的水把阳光折向墙面，水线下方映出两束亮纹。主图采用 Mitsuba 3 光谱渲染，花瓣颜色以硫华菊的实测反射光谱为基础，玻璃杯和水的焦散用五个波长分别追踪。

三版共用 `After rain` 主机位、74.76 mm 镜头和 72.35 cm 对焦距离。成片都是 3584 × 4096 的 16 位 sRGB PNG。两张写实成片都使用 f/4.35、1.5° 的太阳和 AgX Medium High Contrast。

[光谱渲染与对照实验](mitsuba/README.md)记录了花瓣透光、色散和偏振的处理。下载后在浏览器打开 [Compare.html](mitsuba/Compare.html)，可以在同一位置放大对比两张写实成片。

### Cycles 版

[![第二次开花 · Cycles](Cycles.jpg)](Bloom%20Again%20-%20Cycles.png)

原写实版保留为 Cycles 版。工程内嵌 13 张贴图，其中两张记录了杯子折射到墙面和木板的光。用 Blender 5.3.1 打开工程，数字键盘 0 切到主机位，按 F12 渲染这一版。

### 水彩版

[![第二次开花 · 水彩](Watercolor.jpg)](Bloom%20Again%20-%20Watercolor.png)

窗边的逆光最初参考了 Steve Hanks 的[《Sunrise Springs》](https://stevehanks.info/products/steve-hanks-sunrise-springs)。这一版又对照了[《Windowsill》](https://gallerix.org/storeroom/1910072626/N/846790786/) 的窗棂与叶片、[《Quiet Repose》](https://gallerix.org/storeroom/1910072626/N/1764683566/) 的暖灰墙面，以及[《Sunshine After the Rain》](https://gallerix.org/storeroom/1910072626/N/1187239261/) 里被木板接缝截断的倒影。

[水彩脚本](studio/watercolor.py)沿用主机位，光圈收至 f/25。先在每片花瓣自己的 UV 坐标上铺赭红和杏黄，再沿褶皱加上两头收尖的细笔。朝光的叶缘留亮，叶脉在暗处渐隐。木板靠窗的一侧顺着木纹挑出几道天光。

Cycles 在渲染时把花叶、杯与水、墙与木板的覆盖率分别写进 `Watercolor masks` 通道的红、绿、蓝分量。合成时，杯沿和花茎沿用原始轮廓，深色在轮廓内侧积聚。墙和木板上明度接近的色块可以彼此渗开。纸纹只影响颜料深浅，画面坐标保持固定。

## 后台渲染

按[下载说明](../README.md#下载工程)用 Git LFS 拉取 Blender 文件后，在 `bloom-again/` 运行。三版都需要 Python 3 和 Blender。主图另需安装 [uv](https://docs.astral.sh/uv/)，首次运行会自动准备 Mitsuba 3 环境，并下载、校验花瓣反射光谱。Blender 装在其他位置时可用 `BLENDER` 指定可执行文件。

| 成片 | 命令 | 默认输出 |
| --- | --- | --- |
| Mitsuba 3 主图 | `./bloom render` | `build/Photo - Render.png` |
| Cycles 版 | `./bloom render --cycles` | `build/Cycles - Render.png` |
| 水彩版 | `./bloom render --watercolor` | `build/Watercolor - Render.png` |

加 `--proof` 快速试渲，例如 `./bloom render --proof`。试片文件名中的 `Render` 会换成 `Proof`。可用 `--output` 指定其他 PNG 文件，或用 `--scene` 选择另存的工程。再次运行会更新对应输出，保留本目录的三张成片。

## 检查与重建

打开主文件或直接渲染都可以跳过这两步。

| 目的 | 命令 | 结果 |
| --- | --- | --- |
| 检查主文件与制作记录是否一致 | `./bloom check` | 只读检查，错误时返回非零退出码 |
| 修改建模脚本后重新生成场景 | `./bloom rebuild` | 在新进程中检查副本，通过后更新 `build/Rebuilt.blend` |

重建从主文件读取 13 张封装贴图，按脚本和已保存的雕刻位移组装场景。**手工改过的网格请另存**，这类修改不会自动写回脚本。要保留一次重建结果，可运行 `./bloom rebuild "Study.blend"`，自定义路径必须是新文件。

[维护说明](studio/README.md)介绍移动杯子后如何更新折光、如何单独重放笔刷，以及哪些文件决定成片效果。

## 05c 组里有什么

在大纲视图展开 `05c   |   The other shoot`。新花外面一片片绿色的结构叫总苞片，中央承托小花的部分叫花托。形态参考了 [DETenaglia 的硫华菊花背照片](https://www.missouriplants.com/Cosmos_sulphureus_page.html)、[《深圳植物志》的硫磺菊条目](https://www.iplant.cn/fsz/info/Cosmos%20sulphureus) 和 [World Flora Online 的形态描述](https://www.worldfloraonline.org/taxon/wfo-0000030713)。模型里，八片外苞比内层更窄，尖端向外翻。内层薄一些，呈黄绿色，沿着花瓣根部向上长。

| 模型部位 | 对象名 | 原生雕刻笔数 | 平均模型厚度 |
| --- | --- | ---: | ---: |
| 花梗上端与花托 | Lateral shoot | 19 | 连续的实心模型 |
| 8 片外层总苞片 | Guard 1–8 | 56 | 0.075 mm |
| 8 片内层总苞片 | Veil 1–8 | 72 | 0.062 mm |
| 8 片舌状花 | Uncurling 1–8 | 112 | 0.115 mm |

厚度是根据薄边和折叠处的光影作的建模估计，表中数值由模型前后表面的顶点间距算出。花头朝镜头方向转了 29°，还能看到部分未开的管状花。开度、色素分布与散射距离均有艺术调整。

## 雕刻和材质如何配合

1. [profiles.py](studio/profiles.py) 建立二十五块起始曲面。花梗顶部与花托共用一圈圈连续的网格，外层总苞的根部沿着纵向棱线分布。
2. [carve.py](studio/carve.py) 在 Blender 后台启动 Sculpt Mode，调用原生笔刷。用 Grab 翻动边缘，用 Draw 提起主筋，用 Crease Sharp 压入侧沟，再用 Smooth 收掉过硬的折线。新花共 259 笔，每一笔都记录了有位移的顶点。老花等部位原有的 200 笔另计。
3. [flower.py](studio/flower.py) 将位移从工作坐标转回场景，减弱根部变形，按部位保留约 92% 到 96% 的位移。[skins.py](studio/skins.py) 最后才建立正反面和薄边。若先加厚再雕，紧卷的边角更容易翻折。选中花瓣或苞片，用电子表格编辑器的顶点域可以查看 `Thickness (mm)`。
4. [tissue.py](studio/tissue.py) 用沿生长方向的 UV 控制叶脉、色斑与粗糙度。外苞在脊线附近有紫褐色，内层在边缘渐薄。苞片和花瓣使用实体表面。Cycles 版采用 Random Walk 次表面散射，Mitsuba 3 主图按[花瓣厚度和波长](studio/spectral/materials.py)估算透光。[hairs.py](studio/hairs.py) 把稀疏的锥形细毛放在雕完的表面。
5. [verify.py](studio/verify.py) 核对笔触与位移记录、主机位、封装贴图和窗扇开合。另检查两朵花的十六片舌状花和十六片新总苞片的厚度、闭合性、自交与相互穿插，并确认每片新花组织的根部都接触花托。

原花及叶片的建模、笔触和位移在 [studio/scene](studio/scene/)，新花共有 [259 笔](studio/passes.json)，对应[笔刷轨迹](studio/paths.json.gz)和[顶点位移](studio/offsets.npz)。模型已经写入全部形变，打开工程即可接着雕。工程内的文本 01 至 05 记录了雕刻和色度计算。

## 素材与历史

主图按波长读取硫华菊的[花瓣反射数据](https://doi.org/10.6084/m9.figshare.21081025.v2)。复算 Cycles 版的 RGB 色相时，将 [spectra.zip](https://ndownloader.figshare.com/files/37688025)、[CIE 1931 表](https://files.cie.co.at/Publications-datasets/CIE_xyz_1931_2deg.csv) 和 [D65 表](https://files.cie.co.at/Publications-datasets/CIE_std_illum_D65.csv) 放在同一目录，将目录路径传给 [spectrum.py](studio/scene/spectrum.py)。反射光谱无法给出透射率。厚度尺度借鉴了[菊苣舌状花的数据](https://pmc.ncbi.nlm.nih.gov/articles/PMC4874715/)，雕刻用的厚度和散射距离是艺术估计。

墙和木板使用 Poly Haven 的 CC0 扫描素材，包括[风化灰泥](https://polyhaven.com/a/blue_plaster_weathered)、[剥落漆面](https://polyhaven.com/a/peeling_painted_wall)、[旧木板](https://polyhaven.com/a/worn_planks)和[蓝漆木板](https://polyhaven.com/a/blue_painted_planks)。窗框参考 [Crittall W20 钢窗节点图](https://planning.welhat.gov.uk/Document/Download?fileName=Crittall+W20-Windows-Drawing-09.24.pdf&imageId=573430&isPlan=True&module=PLA&planId=563430&recordNumber=107688)。

`bloom-again/v1.3.1` 保留清理前的完整项目。`bloom-again/v1.3.2` 保留赛璐璐版。`bloom-again/v1.3.3` 保留第一版水彩。用 `git tag --list 'bloom-again/*'` 查看历史版本。
