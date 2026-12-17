# 一层与后院 · 从玄关到后院

一层成片采用与参考截帧相同的 1080 × 1920 竖屏画幅。全片 36 秒，30 fps，共 1080 帧。单台相机以行走速度从玄关穿过一层走到后院，镜头连续，焦距固定。所有正式画面在本机用 Blender Cycles 和 Metal 计算，调色期间按位置平滑过渡。

打开[同步路线页](index.html)，点击空间名称可以跳到对应位置。切换成片和预演时保留播放进度。地图标记相机的位置和朝向，路线来自 Blender 工程，平面上的家具体块为示意。灰模与局部写实测试保留静音。

| 文件 | 用途 |
| --- | --- |
| [Room Tour 配乐标注版](一层-RoomTour.mp4) | 白色片头与空间标注，原创电钢琴、拨弦和轻打击乐，附环境声 |
| [无字幕环境声版](一层-无字幕环境声.mp4) | 没有音乐与文字，开门、步行与院中鸟鸣按相机运动合成 |
| [关键画面](关键画面/) · [音频](音频/) | 9 张无字画面，配乐、环境声及混音的 48 kHz WAV 文件 |
| [成片检查](成片检查.json) | 时长、视频格式、音频峰值、逐帧检查、画面一致性抽测及文件校验值 |
| [新版灰模](一层-连续运镜-60帧.mp4) | 36 秒，720 × 1280，60 fps。查看转身、动线、门洞与家具净空 |
| [初版灰模](一层-连续运镜预演.mp4) | 36 秒，540 × 960，30 fps。保留作对照 |
| [连续漫游工程](一层连续漫游.blend) | 已内嵌贴图。1–1080 帧，30 fps，单台相机，固定焦距 17.9 mm，竖向传感器 36 mm |
| [餐桌写实小样](餐桌-新路线写实测试.mp4) | 新路线第 540–599 帧，2 秒，1080 × 1920，30 fps，原速 |
| [花束局部对照](花束-同机位去闪对照.mp4) | 旧机位第 163–215 帧同步裁切，左右半速播放。左侧为原始 16 采样，右侧为 32 采样加跨帧处理 |

## 如何看

- 第 6–9 秒从阅读角转向餐桌，注意装饰树的边缘。第 12 秒从桌尾绕到健身区，第 18–20 秒看花瓣、玻璃花瓶和吊灯细线。第 28 秒过门，第 31–34 秒转向遮阳伞，留意树叶和院门。
- 新版取 8,640 个真实场景时刻，900 × 1600，每个时刻使用 8 次抗锯齿采样。每 4 个连续时刻加权合并为一帧，再低通缩至 720 × 1280。没有使用生成式补帧。灰模省略镜面反射、透光窗片、长虹玻璃细竖纹和石材细脉，完整几何保留在写实工程中。
- 调整装饰树、豆袋椅和小吊灯的位置，给玄关一侧留出过道。移动镜外入口后墙并调整桌尾弧线。沿路线每 3 帧用 7 个高度、24 个水平朝向抽测，最近的门侧包套距路径中心约 30 厘米，桌边约 32 厘米。结果只用于动画穿模检查，户型和尺寸未实测。
- 写实测试采用固定种子、32 采样、0.36 帧快门、精确预滤和高质量降噪，降低叶片的镜面高光。前后各最多取 3 帧按画面运动对齐。遇到遮挡、颜色差异过大或正反向位移不一致时减少邻帧权重。
- [灰模检查](preview-check.json)在统一画幅和 1/30 秒间隔下，对 8 段画面分别估计运动，再比较对齐后的灰度差。[花束检查](flower-check.json)对 36 对相邻帧的同一区域使用相同位移。对齐后仍包含真实反光、遮挡或估计误差，数值仅用于比较这些片段，不代表整片去闪百分比。

[路径检查](path-check.json) · [脚本目录](../../tools/tour/) · [技术计划](../../PLAN.md)

## 写实视频的制作记录

本次在 `work/walk/master` 保存逐帧原图，在 `work/walk/stable` 保存时域降噪结果，`work/walk/graded` 保存调色结果。复用了同一工程的第 537–602 帧原图，重新按全片的连续时序去闪和调色。配乐和环境音由本地脚本生成，步点来自相机步态。房间比例、光照、走廊、楼梯上段和邻栋外观依据有限视角估算。

以下为本次使用的全片处理命令。已有 1080 帧原图可直接从时域处理开始。脚本需要 Python 3.11、NumPy、SciPy、OpenCV、Numba 和带 drawtext 的 FFmpeg。本机标题字体为 Times New Roman Bold 和宋体。

```sh
BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
SCENE="renders/ground-walk/一层连续漫游.blend"
"$BLENDER" -b "$SCENE" -P tools/tour/stable_render.py -- 1 1080 master 32
python3 tools/tour/temporal.py master stable 1 1080 --resume
python3 tools/tour/score.py --walk
python3 tools/tour/walk_finish.py all
python3 tools/tour/check_walk.py
python3 tools/tour/publish_walk.py
```

## 复现新版

以项目根目录为工作目录。以下命令使用本机 Blender 5.3.1 与 Metal。合成需要 FFmpeg，时域处理需要 Python、NumPy 和 OpenCV。文件夹 `work/walk` 存放过程文件。

```sh
BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
SCENE="renders/ground-walk/一层连续漫游.blend"
"$BLENDER" -b "$SCENE" -P tools/tour/clearance.py
AA=8 RES=900 "$BLENDER" -b "$SCENE" -P tools/tour/playblast.py -- 7 8646 8 smooth
python3 tools/tour/assemble_view.py
python3 tools/tour/check_preview.py
"$BLENDER" -b "$SCENE" -P tools/tour/stable_render.py -- 537 602 table 32
python3 tools/tour/temporal.py table table-stable 537 602
python3 tools/tour/encode_test.py
```

视口及写实输出按序号跳过已存在的原始帧。变更路线或材质后，应给新版预留独立目录，避免混入旧帧。工程切回 Blender 的实体视图时，玻璃可能显示为不透明色块，最终效果以 Cycles 为准。
