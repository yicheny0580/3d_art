# 第二次开花 · Mitsuba 3 光谱渲染

[Mitsuba 3 主图](../Bloom%20Again.png) · [Cycles 版](../Bloom%20Again%20-%20Cycles.png) · [滑动对比](Compare.html) · [作品与渲染入口](../README.md#后台渲染)

[![第二次开花，Mitsuba 3 渲染](../Preview.jpg)](../Bloom%20Again.png)

在本地浏览器打开 [Compare.html](Compare.html)，按 1 看 Cycles，按 2 看 Mitsuba，按 3 回到分界线。点「新花」看花瓣背后透出的影子，再点「焦散」看玻璃杯投在墙上的亮纹。两张 PNG 都是 3584 × 4096、16 位 sRGB。

## 哪些地方值得看

**新花的逆光。** 花瓣靠近花心处的一束细褶，在 Mitsuba 版能一直读到较暗的根部。老花几片下垂花瓣的边缘也更深。Cycles 的橙色过渡更柔和，尤其是左侧下翻的薄边。

**杯子的投影。** 注意水线以下，拱形亮纹收成两束，穿过灰泥时又被凹凸打散。两版都单独计算了折射光。Mitsuba 版让不同波长的光落在略有差异的位置，经过景深和墙面颜色的影响，色边很轻。

### 拆开看偏振与色散

每组都从太阳方向发射 3 亿条路径，使用相同的随机序列、遮挡物和接收面。一次只关闭一项，统计五个波段的焦散图与完整模型之间的差异。

| 关闭的效果 | 墙面分布差异 | 木板分布差异 | 开启后墙面总量变化 |
| --- | ---: | ---: | ---: |
| 连续反射、折射中的偏振 | 0.92% | 0.98% | +0.43% |
| 玻璃和水的色散 | 4.00% | 7.36% | −0.13% |

分布差异等于各波段、各像素的绝对差之和除以对照组总和。这里的总量是五张接收图数值之和，未按日照光谱或人眼灵敏度加权。数值包含蒙特卡洛采样误差，只描述光在表面如何重新分布，不能换算成成片的画质分数。

[![墙面接收到的折射光，三个波长分别映射到红绿蓝](Caustics.png)](Caustics.png)

上图将墙面上 690、516、430 nm 三个波长的计算结果分别显示为红、绿、蓝。黑色区域没有收到来自杯子的光。为了看清分离的边缘，这张诊断图省略了墙面色素、日光颜色和镜头虚化。

## 怎么渲染的

- **场景与相机**　[导出脚本](../studio/spectral/export.py)用 Blender 的几何节点读取原工程的模型和材质场。保留两朵花的雕刻、三层折射界面和窗外的遮光几何。使用原机位、74.76 mm 镜头、f/4.35 九叶光圈、72.35 cm 对焦距离和 1.5° 太阳。
- **花瓣**　[材质脚本](../studio/spectral/materials.py)读取 [Shrestha 等人的硫华菊数据](https://doi.org/10.6084/m9.figshare.21081025.v2)，在 360–700 nm 范围内每 1 nm 取一个反射率样本。原作的局部色素分布调节曲线的位置和强度。数据没有提供透射率，透光使用随波长和模型厚度变化的薄层近似。Cycles 使用 Random Walk 次表面散射。
- **玻璃和水**　[光子追踪](../studio/spectral/caustics.py)在 430、467、516、584、690 nm 分别计算受光位置，沿实际墙面和木板收集通量。忽略原作内嵌的两张焦散图。折射率以原工程的 1.516 和 1.333 为基准，色散系数为估计值。[介质界面](../studio/spectral/optics.py)使用 Mitsuba 的 Mueller 矩阵跟踪 Stokes 向量，漫反射后重置偏振。
- **成像**　[相机积分器](../studio/spectral/render.py)使用 Mitsuba 3.9.1 的 `metal_ad_spectral`、Mitsuba 薄透镜相机和 Dr.Jit。通常每条相机路径并行采四个波长，折射进入杯体后保留一个波长，以便各波长沿不同方向传播。全幅每像素 192 次采样，杯子区域增至 512 次。保留原始浮点 EXR，成片先抑制孤立的异常亮点，再用 Open Image Denoise 降噪，再交给[原作合成器](../studio/spectral/print.py)处理暗角、辉光、镜头效果和颗粒，沿用 AgX Medium High Contrast 和 −0.168 EV。

对照图使用仓库中已有的 Cycles 成片。移植时对面光源强度、灰泥反射率和花瓣色素做了调整，部分细节按顶点插值，间接光采用有限次漫反射。两版有相同的拍摄条件和后期流程，材质模型和采样预算各有不同。单看两张成片无法把差异都归因于渲染器。

## 复现

在 `bloom-again/` 目录运行。测试环境为 Apple M4 Pro、Blender 5.3.1、Python 3.12 和 uv。首次运行会安装脚本中锁定的依赖，并下载、校验原项目引用的[反射光谱压缩包](https://ndownloader.figshare.com/files/37688025)。

```sh
./bloom render --proof
uv run studio/spectral/run.py --controls
./bloom render
```

[bloom](../bloom) 默认调用[光谱渲染脚本](../studio/spectral/run.py)。试片写入 `build/Photo - Proof.png`，全幅写入 `build/Photo - Render.png`。主工程的光学对照和中间文件保存在 `build/mitsuba/`，包括降噪前后的 `negative.exr`、`negative-clean.exr` 和记录采样参数的 `negative.json`。运行 `uv run studio/spectral/run.py --refresh --proof` 可强制重新导出并试渲。

如需指定其他安装位置，可设置 `BLENDER` 和 `OIDN_LIBRARY`。CPU 可设置 `MI_VARIANT=llvm_ad_spectral`。全幅在 Metal 上完成。主渲染耗时 512.85 秒，不含场景导出、光子预计算、降噪和合成。这个时间包含同时运行对照试验带来的开销。
