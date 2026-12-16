# 第二次开花 · Bloom, Again

[写实全幅](Bloom%20Again.png) · [水彩全幅](Bloom%20Again%20-%20Watercolor.png) · [打开 Blender 工程](Bloom%20Again.blend)

> 雨停了。我走到窗边，想把那半杯水倒掉。
>
> 旧墙上还剩一小片夕阳。第二朵花，我先看见的是它的影子。
>
> 我又往杯里添了点水。

请先按[下载说明](../README.md#下载工程)用 Git LFS 拉取 Blender 文件。工程只有一个场景和一台相机 `After rain`。两张成片共用 74.76 mm 主机位、72.35 cm 对焦距离与 3584 × 4096 画幅，均为 16 位 sRGB PNG。工程内嵌了 13 张贴图。用 Blender 5.3.1 打开，数字键盘 0 切到主机位，F12 渲染写实版。

## 两种渲染

写实版用 Cycles、AgX Medium High Contrast、f/4.35 和 1.5° 的太阳。墙上的花影由两朵花遮住阳光形成。玻璃杯与水面的折光单独预计算，再与墙面和木板的颜色叠加。

### 水彩版

[![第二次开花 · 水彩](Watercolor.jpg)](Bloom%20Again%20-%20Watercolor.png)

在最低的那片花瓣上，雨还差一滴才下完。

窗边的逆光最初参考了 Steve Hanks 的[《Sunrise Springs》](https://stevehanks.info/products/steve-hanks-sunrise-springs)。这一版又对照了[《Windowsill》](https://gallerix.org/storeroom/1910072626/N/846790786/) 的窗棂与叶片、[《Quiet Repose》](https://gallerix.org/storeroom/1910072626/N/1764683566/) 的暖灰墙面，以及[《Sunshine After the Rain》](https://gallerix.org/storeroom/1910072626/N/1187239261/) 里被木板接缝截断的倒影。

[水彩脚本](studio/watercolor.py)沿用主机位，光圈收至 f/25。先在每片花瓣自己的 UV 坐标上铺赭红和杏黄，再沿褶皱加上两头收尖的细笔。朝光的叶缘留亮，叶脉在暗处渐隐。木板靠窗的一侧顺着木纹挑出几道天光。

Cycles 在渲染时把花叶、杯与水、墙与木板的覆盖率分别写进 `Watercolor masks` 通道的红、绿、蓝分量。合成时，杯沿和花茎沿用原始轮廓，深色在轮廓内侧积聚。墙和木板上明度接近的色块可以彼此渗开。纸纹只影响颜料深浅，画面坐标保持固定。

## 后台渲染

在 `bloom-again/` 目录运行以下命令。入口 [bloom](bloom) 只用 Python 3 标准库，会查找 macOS 默认安装位置或 `PATH` 中的 Blender。其他安装位置可以用 `BLENDER` 指定可执行文件。

```sh
./bloom render
./bloom render --watercolor
```

加 `--proof` 快速试渲。输出默认写入 `build/`，试渲、全幅、写实和水彩各有独立文件名。再次运行会更新对应输出。可用 `--output` 指定其他 PNG 文件，或用 `--scene` 选择另存的场景。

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
4. [tissue.py](studio/tissue.py) 用沿生长方向的 UV 控制叶脉、色斑与粗糙度。外苞在脊线附近有紫褐色，内层在边缘渐薄。苞片和花瓣都用实体表面与 Random Walk 次表面散射，投影由同一份几何体产生。[hairs.py](studio/hairs.py) 把稀疏的锥形细毛放在雕完的表面。
5. [verify.py](studio/verify.py) 核对笔触与位移记录、主机位、封装贴图和窗扇开合。另检查两朵花的十六片舌状花和十六片新总苞片的厚度、闭合性、自交与相互穿插，并确认每片新花组织的根部都接触花托。

原花及叶片的建模、笔触和位移在 [studio/scene](studio/scene/)，新花共有 [259 笔](studio/passes.json)，对应[笔刷轨迹](studio/paths.json.gz)和[顶点位移](studio/offsets.npz)。模型已经写入全部形变，打开工程即可接着雕。工程内的文本 01 至 05 记录了雕刻和色度计算。

## 素材与历史

硫华菊的色相计算使用[花瓣反射数据](https://doi.org/10.6084/m9.figshare.21081025.v2)。复算时，将 [spectra.zip](https://ndownloader.figshare.com/files/37688025)、[CIE 1931 表](https://files.cie.co.at/Publications-datasets/CIE_xyz_1931_2deg.csv) 和 [D65 表](https://files.cie.co.at/Publications-datasets/CIE_std_illum_D65.csv) 放在同一目录，将目录路径传给 [spectrum.py](studio/scene/spectrum.py)。反射光谱无法给出透射率。厚度尺度借鉴了[菊苣舌状花的数据](https://pmc.ncbi.nlm.nih.gov/articles/PMC4874715/)，雕刻用的厚度和散射距离是艺术估计。

墙和木板使用 Poly Haven 的 CC0 扫描素材，包括[风化灰泥](https://polyhaven.com/a/blue_plaster_weathered)、[剥落漆面](https://polyhaven.com/a/peeling_painted_wall)、[旧木板](https://polyhaven.com/a/worn_planks)和[蓝漆木板](https://polyhaven.com/a/blue_painted_planks)。窗框参考 [Crittall W20 钢窗节点图](https://planning.welhat.gov.uk/Document/Download?fileName=Crittall+W20-Windows-Drawing-09.24.pdf&imageId=573430&isPlan=True&module=PLA&planId=563430&recordNumber=107688)。

`bloom-again/v1.3.1` 保留清理前的完整项目。`bloom-again/v1.3.2` 保留赛璐璐版。`bloom-again/v1.3.3` 保留第一版水彩。用 `git tag --list 'bloom-again/*'` 查看历史版本。
