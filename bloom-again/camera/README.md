# 第二次开花 · 两个机位

雨水在玻璃上已经流下去，花瓣上还有一滴。

[全幅](Bloom%20Again.png) · [《最后一滴》iPhone 壁纸](iPhone.jpg) · [壁纸 16 位原图](iPhone.png) · [Blender 工程](Bloom%20Again.blend)

用 Blender 5.3.1 打开工程，在顶栏的场景菜单选择画面，按 F12 渲染。两幅使用 Cycles，13 张贴图已打包。两台相机与各自的合成器可以单独调整。花、雨窗、杯子、灯光和其余布景由两幅共享。

| 场景 | 16 位 sRGB PNG | 焦距 | 光圈 | 对焦距离 | 最高采样数 |
| --- | --- | --- | --- | --- | --- |
| Bloom, Again · 第二次开花 | 3200 × 4000 | 66.1 mm | f/14.21 | 67.1 cm | 256 |
| iPhone · 最后一滴 | 1980 × 4302 | 66.1 mm | f/24 | 44.666 cm | 320 |

## 全幅

相机从[上一版](../petals/studio/README.md)沿镜头轴线后退 2.5 厘米，对焦距离增加同样的长度，焦平面留在原位。保留原先投在墙上的花影、杯底的折光和左下角的窗撑。

## 锁屏

相机绕花托横移约 23°，降低约 6.7°。花托所在平面的取景宽度为 52.9 毫米。花瓣尖悬着的水滴落在画面从左数约 69.5%、从上数约 83% 的地方。收小光圈后，玻璃上细长的流痕和沿途的水珠仍然可辨。

壁纸的合成器在画面上方渐进减光，最上方降低 1.14 档，给浅色时间数字留出暗部。照片里没有字和控件。JPEG 按 [iPhone 16 Pro Max 的屏幕尺寸](https://support.apple.com/zh-cn/121032) 导出为 1320 × 2868。其他长宽比可用原图另行取景。

## 后台重渲

在 macOS 上从当前目录执行。前两条命令分别写入两张 PNG，第三条从竖幅等比导出 JPEG。运行后会覆盖同名成片。

```zsh
../petals/studio/blender --disable-autoexec "$PWD/Bloom Again.blend" -P "$PWD/studio/render.py" -- print
../petals/studio/blender --disable-autoexec "$PWD/Bloom Again.blend" -P "$PWD/studio/render.py" -- iphone
sips -z 2868 1320 -s format jpeg -s formatOptions 98 iPhone.png --out iPhone.jpg
```

若要从上一版重建工程，[compose.py](studio/compose.py) 负责移动全幅机位，并调用 [iphone.py](studio/iphone.py) 新建竖幅场景。下面的命令会重新写入本目录的 `Bloom Again.blend`。

```zsh
../petals/studio/blender --disable-autoexec "$PWD/../petals/Bloom Again.blend" -P "$PWD/studio/compose.py"
```
