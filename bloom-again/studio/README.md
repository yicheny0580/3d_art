# 《第二次开花》维护说明

在项目目录 `bloom-again/` 下运行命令。日常操作见[渲染](../README.md#后台渲染)和[检查与重建](../README.md#检查与重建)。

## 场景从哪里来

- **Mitsuba 3 主图**　`./bloom render` 通过 [spectral/run.py](spectral/run.py) 从 [Bloom Again.blend](../Bloom%20Again.blend) 导出场景，计算焦散并渲染，最后用 Blender 完成合成。详见[光谱渲染说明](../mitsuba/README.md)。
- **Cycles 和水彩**　`./bloom render --cycles` 和 `./bloom render --watercolor` 使用 [render.py](render.py)，选水彩时额外应用 [watercolor.py](watercolor.py)。Blender 内的 F12 仍渲染 Cycles 版。场景里的版本号 `v1.3.2` 和“动画风格”说明记录的是封装时的历史状态。
- **重建**用主文件作素材库，取出十张扫描贴图、杯面使用痕迹和两张折光图。[build.py](scene/build.py) 新建场景，[compose.py](scene/compose.py) 确定构图和最终拍摄参数，[flower.py](flower.py) 添加新花，[pack.py](pack.py) 封装副本。如果主文件只是 Git LFS 指针，先运行 `git lfs pull` 取回它。
- **参数**按部位收在 [preset.json](scene/preset.json)。重建不再从同名的 shell 变量读取美术参数。`courtyard projection` 中的 66.1 mm 用来定位窗外树枝。主机位的 74.76 mm 在 [photography()](scene/compose.py) 里确定。
- **检查**用 [verify.py](verify.py) 核对作品基准，包括 [13 张贴图的哈希](maps.json)、镜头、雕刻记录、花瓣和苞片的几何关系、窗扇的 38 个开合位置、Cycles 和水彩版的采样设置与水彩遮罩。可以用 `./bloom check "Study.blend"` 指定待检查的副本。

若有意修改镜头或太阳角度等受检查的参数，用 `./bloom rebuild --draft` 跳过成片基准检查。草稿写入 `build/Draft.blend`，原先通过检查的 `build/Rebuilt.blend` 会保留。试渲草稿用 `./bloom render --proof --scene build/Draft.blend`。

`build/` 只放本机产物，不进 Git。若希望在 Blender 里查看水彩节点，可以运行以下命令。保留改动时请另存副本。

```sh
/Applications/Blender.app/Contents/MacOS/Blender --disable-autoexec "$PWD/Bloom Again.blend" -P "$PWD/studio/watercolor.py"
```

## 杯子、窗扇或太阳移动后

把调整后的场景另存为 `Study.blend`。主图可直接用 `./bloom render --scene "Study.blend" --proof` 试渲。Mitsuba 3 会按工程路径分别缓存几何体和焦散，修改工程后会重新计算。

要更新 Cycles 和水彩版共用的折光贴图，运行以下命令。

```sh
./bloom light "Study.blend"
```

[折光工具](retrace.py) 在临时目录用 C++17 编译 [photons.cpp](photons.cpp)，默认使用 `clang++`，也可以用 `CXX` 指定编译器。它按照场景的玻璃、水和遮挡物追踪 5,400 万条光路，把 `return.exr` 和 `board.exr` 封装进同目录的 `Study - Light.blend`。重名时自动编号。花影仍由 Cycles 计算。大幅改变机位后请另外检查水彩版的杯壁高光。

## 研究原生雕刻过程时

```sh
./bloom replay young
./bloom replay original
```

两项互相独立。新花的 259 笔从 [profiles.py](profiles.py) 生成的曲面开始。老花、落瓣和叶子的 200 笔需要未雕刻的网格，工具会从本地 Git 标签 `bloom-again/v1.0.0` 读取底模，并交给 Git LFS 还原。若浅克隆缺少该标签，可先运行 `git fetch origin tag bloom-again/v1.0.0`。仅这项重放需要历史版本。

原始笔刷脚本会向脚本所在目录写文件。入口先复制脚本到临时目录，成功后只导出笔数统计、笔刷轨迹和顶点位移到 `build/strokes/young/` 或 `build/strokes/original/`。再次试验请用 `--output` 指定新目录。原生笔刷在重复运行时可能有微小浮点差异，重建始终使用仓库内审核过的位移。
