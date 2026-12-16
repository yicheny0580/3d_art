# 第二次开花 · 雕刻版

雨停了。花还低着头，光替它又开了一次。

[全幅原图](../Bloom%20Again.png) · [《最后一滴》近景](../Last%20Drop.png) · [Blender 工程](../Bloom%20Again.blend) · [花枝白模](tests/maquette.png)

Blender 5.3.1 与 Cycles。打开工程并按 F12 即可渲染全幅。工程中已经打包全部 13 份材质和光照贴图。全幅按 66.1 mm 镜头、64.6 cm 对焦距离和 f/14.21 光圈布置。近景沿同一条视线重新采样，焦点移到距相机 62.9 cm 的花心附近。两幅都直接从工程输出 16 位 RGB PNG。

## 从哪里看雕刻

在 Blender 的大纲视图展开 04 组，选择已高亮的 `Ray    03`，按数字键盘的小数点将视图移到这一瓣。切到实体着色，侧着看靠近瓣尖的凹褶和两条不对称的卷边。对象的自定义属性里有这片花瓣的笔数、原始雕刻位移峰值和转移权重。每片花瓣、落瓣和叶片都可以继续编辑。花粉、水滴和叶脉是独立几何体，大幅修改花瓣或叶片后要检查它们的接触位置。

### 一共 200 笔

先在 [carve.py](carve.py) 中读入初版的网格。Blender 在后台进入 Sculpt Mode，从 Essentials 载入笔刷，按指定的路径、视角、半径和压力调用 `bpy.ops.sculpt.brush_stroke`。左上方那片的卷边用斜角抓起，再从正面刻出长褶，末尾降低压力。叶片在原来的相机画面上选定位置，沿叶缘向不同方向拉动。

| 工具 | 笔数 | 在这枝花上的用途 |
| --- | ---: | --- |
| Grab | 78 | 改变瓣尖朝向、叶缘卷曲以及相邻花瓣的高差 |
| Draw | 30 | 在瓣面堆起细长的褶脊 |
| Crease Sharp | 41 | 收紧褶沟和叶脉附近的凹面 |
| Smooth | 51 | 减弱笔触接缝，留住主褶 |

八片舌状花共 121 笔，落瓣 29 笔，叶片 50 笔。雕刻共记录 6084 个输入采样点。程序每笔后读取顶点验证位移，得到 [brushes.json](brushes.json)。[paths.json.gz](paths.json.gz) 保存各笔的实际输入，[brushes.npz](brushes.npz) 保存每个网格在雕刻前后的顶点坐标差，单位为厘米。

[flora.py](flora.py) 和 [leaves.py](leaves.py) 保留顶点的对应关系，把这些位移转移到调整过瓣宽、着生角度和叶轴的网格上。花瓣用原位移的 74.4%，叶片用 81.1%。随后缓和局部折叠，使落瓣顺着木纹起伏。工程里保存的是完成后的网格，可继续雕刻。笔触历史保存在制作文件中，打开成品后无法用撤销键逐笔回退。

### 细看花、叶和水

- [heart.py](heart.py) 用曲面塑造花盘内的 29 朵管状花。中心四朵尚未打开，外围有五裂花冠、红褐色花药、伸出的分叉花柱和附着的花粉。
- [foliage.py](foliage.py) 控制叶脉之间的绿色、边缘失绿和小斑点。[stalk.py](stalk.py) 让纵向纤维沿茎的弯曲方向延伸，在折弯处加入压痕和褐色。
- [splash.py](splash.py) 从最下方那瓣的末端取附着点，沿重力方向建立逐渐饱满的水滴。水滴是为静帧制作的曲面，折射由 Cycles 计算。木板的吸水由 [sill.py](sill.py) 中的材质表现，仅在杯脚和钢窗接缝处保留薄水。
- [flare.py](flare.py) 让相邻花瓣彼此遮光，保留花枝投到旧灰泥上的暖色花影。花影的透光色与亮度有艺术调整。杯影内的光纹由 [photons.cpp](photons.cpp) 根据杯壁、水面与日光方向追踪 3600 万条初始光线，预计算到墙面与木板上，亮部强度也有调整。

### 重新渲染

以下命令都在本目录执行。工作站使用 macOS、Apple 芯片和 Metal。渲染脚本会覆盖对应的输出图片。原工程默认 F12 路径单独命名，方便保留成片。

```sh
./blender '../Bloom Again.blend' -P eyes.py
./blender '../Bloom Again.blend' -P proof.py -- final
./blender '../Bloom Again.blend' -P proof.py -- flower
./blender '../Bloom Again.blend' -t 6 -P maquette.py
```

[eyes.py](eyes.py) 核对打包资源、雕刻输入与位移记录，并分组检查八片花瓣、两片落瓣及两片叶子的非相邻三角面穿插。[maquette.py](maquette.py) 临时隐藏布景、替换材质和灯光，渲染侧光白模后退出。

### 从源文件重建

直接渲染无需执行以下步骤。若想重做笔触，第一行从 [初版工程](../../Bloom%20Again.blend) 读取原始网格，在新的纯后台会话里写出三份雕刻数据。第二行复用既有的折光图快速试渲。最后两行编译光线追踪工具、重算折光并覆盖本版工程。已做手工修改时请先另存。

```sh
./blender --disable-autoexec -P carve.py
RAYS=0 ./master study 1200 28
clang++ -std=c++17 -O3 -ffast-math photons.cpp -o trace
./master pack
```

若只移动了杯子、改变水位或改变太阳方向，可在编译工具后运行以下命令，另存带新折光的副本。它按当前墙面、木板与玻璃材质编写。杯脚湿痕和积水需随新位置调整。

```sh
./blender '../Bloom Again.blend' -P retrace.py
```

## 实物与材质来源

花叶造型参考 DETenaglia 的[硫华菊实物照片](https://www.missouriplants.com/Cosmos_sulphureus_page.html)。墙面与窗台沿用 Poly Haven 的四套 CC0 扫描材质，包括[风化灰泥](https://polyhaven.com/a/blue_plaster_weathered)、[剥落漆面](https://polyhaven.com/a/peeling_painted_wall)、[旧木板](https://polyhaven.com/a/worn_planks)和[蓝漆木板](https://polyhaven.com/a/blue_painted_planks)。
