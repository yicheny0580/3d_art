# 第二次开花 · 窗缝里的余雨

雨停了。它的头还低着，光替它又开了一次。

[全幅原图](../Bloom%20Again.png) · [花心近景《最后一滴》](../Last%20Drop.png) · [窗下沿](../Casement.png) · [可拖动的开窗示意图](../Casement.html) · [单瓣侧光](tests/Petal.png) · [Blender 工程](../Bloom%20Again.blend)

本版保存于 `bloom-again/v1.2.0`。作品使用 Blender 5.3.1 和 Cycles。打开工程，按 F12 即可渲染。13 张材质与光照贴图已内嵌，窗扇通过简单表达式驱动。工程内的 `READ ME` 记录了场景的结构和限制。

| 画面 | 像素 | 拍摄方式 |
| --- | --- | --- |
| 全幅 | 3200 × 4000 | 66.1 mm，焦点距离 64.6 cm，f/14.21 |
| 最后一滴 | 2304 × 2304 | 同机位缩小取景范围重新渲染，对焦 62.9 cm，f/15.36 |
| 窗下沿 | 2400 × 1680 | 从窗台上方斜拍，54 mm，f/21，保留原来的光照和场景物件 |
| 单瓣侧光 | 2160 × 1080 | 单独保留一瓣和它的原材质，改用棚灯，关闭景深检查厚度 |

以上原图均为 16 位 RGB PNG，JPEG 用于快速预览。

## 开合和排雨

打开[俯视图](../Casement.html)，拖动滑杆查看销轴的位置。在工程的 06 组里选中 `Open outward   •   hinge axis`，更改局部 Z 轴旋转。0° 关闭，−22.5° 为成片角度，−36° 为限位。改动后恢复 −22.5° 再渲染，杯子的预计算折光和窗外布景都按这个角度制作。

- [frame.py](frame.py) 构造固定框、挡口、胶条、玻璃座、外开扇和下横档。合页轴在外侧，四条边框、玻璃、油灰和雨迹一起转动。下横档外侧有挡水唇，下方的低槽通过四处缺口接到朝室外下倾的斜板。
- [hardware.py](hardware.py) 让两段合页共轴。撑杆一端铆在下横档的折角座上，另一端连着短轨内的滑块。两轴间距恒为 74.5 毫米。已知第一端在圆弧上的位置和第二端所在直线，按勾股定理求出第二端的位置。扇宽和窗撑均为这幅静物设计。图中只画了合页附近的一段，说明下沿如何开合。
- [motion.py](motion.py) 在 0° 到 36° 之间逐度采样，另加 22.5°。检查两销轴、滑块的行程和主要金属构件的三角面相交情况。检查针对建模中的硬件，不计算密封胶压缩、五金受力或流体排放能力。布景靠合页处细节最密，远端门窗五金做了简化。

## 旧痕从哪里来

[enamel.py](enamel.py) 用开窗前的局部坐标固定底漆、青绿色面漆和铜件的氧化痕。再由 [weathering.py](weathering.py) 将材料的变化与几何位置关联。

| 容易留下痕迹的地方 | 模型里的处理 |
| --- | --- |
| 玻璃压入油灰的边线 | 沿实际嵌缝截面放置粉化颗粒与短裂纹。靠玻璃保留浅色，靠框的一侧留不齐的覆漆边 |
| 下横档与边梃的接口、撑座边缘 | 由缝隙向下延伸的褐色旧水痕。底漆和铁锈从破口露出，漆层边缘有真实起伏 |
| 密封条接触区 | 压低旧漆起伏，留下暗色接触印。在木窗台旁的受潮边缘增加翘起的漆片 |
| 轨道两端与销轴 | 滑块行程内留下顺向细擦痕，销轴边圈露出铜色，轨道尽头和压板旁留油垢 |
| 排水槽和外侧斜板 | 槽底留凹液面，排水口切断水膜。斜板上的水路从槽口往外延伸，颗粒集中在折边 |
| 木板和杯脚 | [sill.py](sill.py) 控制木纹方向的吸湿与暗色水印。[splash.py](splash.py) 将薄水限制在杯脚和窗框接缝的低处 |

玻璃两面随同一片弯曲起伏，再叠加不同尺度的细纹。雨滴跟随外侧表面，室内一侧保留擦拭弧线和擦不到的积尘。雨迹、湿度和锈蚀是为静帧构造的形状与材质，未模拟一场降雨或数十年的腐蚀过程。

## 花瓣有多厚

在 04 组选择 `Ray    03`，按数字键盘的小数点聚焦。切到侧视，放大卷边。[单瓣侧光图](tests/Petal.png) 展示的是这一瓣。自定义属性中可读到厚度的最小值、最大值和均值。网格的点属性 `Thickness (mm)` 记录两层对应顶点的间距。

[lamina.py](lamina.py) 从雕刻后的中面生成正反两层。每瓣有 8019 对对应顶点和 356 个侧面，围成 16036 个四边面。褶脊稍厚，边缘和瓣尖较薄。挤出方向在紧卷处局部平滑，湿落瓣跨过木材表面的小毛刺。保存后实测工程中八瓣的点对距离为 **0.071 至 0.214 毫米，算术平均 0.148 毫米**。它是模型的几何量，没有按表面积加权。

厚度尺度取自 van der Kooi 等人研究中菊科菊苣的舌状花。其表 1 报告 146 微米、标准差 53 微米。没有找到对应的硫华菊厚度实测，沿瓣脉、卷边和瓣根的变化由建模估计。[How to colour a flower，表 1](https://pure.rug.nl/ws/portalfiles/portal/79046304/How_to_colour_a_flower_On_the_optical_principles_of_flower_coloration.pdf#page=4)

## 花色和墙影

[flora.py](flora.py) 在一个 Principled BSDF 内使用 Cycles Random Walk 次表面散射。散射权重 0.525，尺度 0.111 毫米，RGB 相对半径为 1、0.59、0.16。数值结合试渲估算。光线经过花瓣时没有按阴影射线或传播距离额外放行，也没有叠加着色的花影。墙上保留的是实际花枝遮住低角度太阳后，灰泥在其他光照下的颜色。

硫华菊的色相参考 Shrestha 等人的[花瓣反射数据集](https://doi.org/10.6084/m9.figshare.21081025.v2)与[测量说明](https://epub.uni-bayreuth.de/id/eprint/8365/1/1-s2.0-S2352340924004815-main.pdf#page=4)。[spectrum.py](spectrum.py) 取橙色花瓣文件的 `Cosmos_sulphureus` 列，以 [CIE D65](https://cie.co.at/datatable/cie-standard-illuminant-d65) 与 [CIE 1931 2° 标准观察者](https://cie.co.at/datatable/cie-1931-colour-matching-functions-2-degree-observer) 对 360 至 700 纳米的交集求和。结果在 [spectrum.json](spectrum.json)。色度超出 sRGB 范围，所以取归一化、裁切后的相对色相，保留瓣根、褶脊和损伤处的颜色差异。黑底测得的反射率不足以反推透射率或散射距离，亮度与散射均有近似。

如需复算色度，将 [Figshare 数据包](https://ndownloader.figshare.com/files/37688025) 保存为 `spectra.zip`，将 [XYZ 表](https://files.cie.co.at/Publications-datasets/CIE_xyz_1931_2deg.csv) 和 [D65 表](https://files.cie.co.at/Publications-datasets/CIE_std_illum_D65.csv) 按原文件名放在同一目录。脚本会核对三份原始文件的 MD5。

```sh
python3 spectrum.py /path/to/measurements
```

窗外的遮光片模拟树冠的空隙。直射光穿过窗玻璃时按两面近似衰减。杯子与水的折光通过 [photons.cpp](photons.cpp) 向杯壁和水面追踪 3600 万条初始光线，写入墙面和木板的两张 EXR，亮部强度有艺术调整。窗台和墙上由杯子造成的亮纹只适用于这组位置与光照。

## 雕刻与重建

这版接着用[雕刻版](../../sculpt/studio/README.md)的 200 笔原生雕刻结果。花冠 121 笔、落瓣 29 笔、两片叶子 50 笔。记录见 [brushes.json](brushes.json)、[paths.json.gz](paths.json.gz) 和 [brushes.npz](brushes.npz)。在雕刻后的中面上制作厚度，再从外表面定位花粉与残水。花粉、叶脉和水滴都是独立网格，大幅编辑后需检查接触位置。

下列命令在本目录执行。封装脚本使用 macOS 的 Blender 和 Metal，渲染脚本会覆盖同名成片。直接按 F12 渲染时使用另一个文件名。

```sh
./blender --disable-autoexec '../Bloom Again.blend' -P eyes.py
./blender '../Bloom Again.blend' -P proof.py -- final
./blender '../Bloom Again.blend' -P proof.py -- flower
./blender '../Bloom Again.blend' -P window_detail.py
./blender '../Bloom Again.blend' -t 8 -P petal_detail.py
```

[eyes.py](eyes.py) 核对打包数据、笔触、网格方向、封闭性、对应点间距与花瓣材质。它检查八片舌状花、两片落瓣和两片叶子三个组内的非相邻三角面是否穿插，并执行窗扇的运动检查。

若要从脚本重建，第一行可选，它从[初版工程](../../Bloom%20Again.blend)读取网格，重新生成雕刻记录。快速试渲复用当前折光图。最后两行编译本地工具并覆盖本版工程，已有手工修改时请先另存。

```sh
./blender --disable-autoexec -P carve.py
RAYS=0 ./master study 1200 28
clang++ -std=c++17 -O3 -ffast-math photons.cpp -o trace
./master pack
```

改动杯子、窗扇或太阳后，可以编译工具并执行下面的命令。它创建带新折光的副本。杯足湿痕、窗外反射和树冠遮挡的位置要按新构图检查。

```sh
./blender '../Bloom Again.blend' -P retrace.py
```

## 实物与扫描材质

花叶造型参考 DETenaglia 的[硫华菊实物照片](https://www.missouriplants.com/Cosmos_sulphureus_page.html)。窗框剖面的构造参照 [Crittall W20 钢窗节点图](https://planning.welhat.gov.uk/Document/Download?fileName=Crittall+W20-Windows-Drawing-09.24.pdf&imageId=573430&isPlan=True&module=PLA&planId=563430&recordNumber=107688)。墙面与窗台使用 Poly Haven 的四套 CC0 扫描材质，包括[风化灰泥](https://polyhaven.com/a/blue_plaster_weathered)、[剥落漆面](https://polyhaven.com/a/peeling_painted_wall)、[旧木板](https://polyhaven.com/a/worn_planks)和[蓝漆木板](https://polyhaven.com/a/blue_painted_planks)。
