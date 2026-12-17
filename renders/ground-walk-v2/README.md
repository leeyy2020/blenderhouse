# 叠墅漫游 · 一层与后院复排

[组装对照](../../index.html#assembly)　[俯视渲染](组装/plan.jpg)　[可编辑 Blender 工程](一层连续漫游.blend)　[同步路线](index.html)

按[一层与后院概念图](../../villa-concept/方案A/原片层级校准稿/01-一层与后院俯视-修订.png)重新组装。图上方是后院，右侧是楼梯。户型和尺度来自视频与概念图推定，仅供镜头演示。上一版工程、灰模和写实成片保存在[原目录](../ground-walk/)。

### 两版成片

[播放配乐和标注版](一层-RoomTour.mp4)　[播放无字幕环境声版](一层-无字幕环境声.mp4)　[关键画面](关键画面/)　[逐帧检查](成片检查.json)

两版均为 36 秒，1080 × 1920，30 fps，每版 1080 帧。全部画面来自复排后的 Blender 场景，使用本机 Cycles 和 Metal 逐帧渲染。静态种子，每帧 32 采样。后期按运动对齐、去闪和调色。脚步声按新路线的步态重新合成。

## 看哪几处

| 漫游时间 | 同一场景的静帧 | 可以核对的内容 |
| --- | --- | --- |
| 00:00 | [玄关](组装/entry.jpg) | 入户门移到底边中央。进门左侧是玄关柜，右侧镜边是换鞋凳。 |
| 00:06 | [阅读角](组装/reading.jpg) | 左下原入口封上，玻璃地板连同下方的采光井移到书架前。 |
| 00:11 | [楼梯与电梯](组装/lift.jpg) | 图案门和呼梯面板朝向餐厅。紧靠折返梯的是电梯井壁，正上方能看见轿厢。 |
| 00:13 | [过厅](组装/lobby.jpg) | 能同时看到电梯、咖啡柜、健身房门洞与入户门。 |
| 00:14 | [健身房](组装/gym.jpg) | 健身房占据右下角。按俯视方向看，力量器械在左，跑步机在右。镜中有倒影。 |
| 00:18 | [餐桌与岛台](组装/wide.jpg) | 桌子嵌入岛台。可对照第 18 秒的[灰模](餐桌-灰模.jpg)与[灯光测试帧](餐桌-写实测试.jpg)。 |
| 00:28 | [从玻璃门回看](组装/island.jpg) · [院内回看](组装/return.jpg) | 从玻璃门能望见居中的玄关。 |
| 00:33 | [后院](组装/patio.jpg) | 木平台和伞下休息区仍在原位。 |

静帧和全景中入户门合上。漫游从门外起步，保留开门动画。俯视图仅在渲染时隐藏顶板、悬灯和镜外布景，再标出墙体剖切面。电梯为静态空间模型。地面下的采光井、窗外、门外与楼梯上段是镜头所需的局部布景。

## 复查

- [组装检查](layout-check.json)记录 18 组物件的包围盒，并复查相机关键时刻的位置和朝向。保留 21 张内嵌贴图。
- [路径检查](path-check.json)按 30 fps 读取 1080 帧，核对单一机位。运动长度取水平坐标累计值 23.524 米。每 3 帧从 7 个高度沿 24 个水平方向抽测，路径中心距桌边最近约 38 厘米，距健身房门洞收边最近约 49 厘米。这里只检查动画穿模。
- [灰模预演](一层-连续运镜-60帧.mp4)为 720 × 1280，60 fps，36 秒。每帧合并 4 个真实相机时刻。灰模省略镜面反射、透光窗片及部分细纹。

## 实时进度

在渲染期间运行 `python3 -B tools/tour/layout_progress.py`，打开本机的 `work/walk-v2/进度.html`。页面每 2 秒读取已写完的渲染、去闪和调色帧。剩余时间按最近 60 帧的耗时中位数估算，只含渲染。两版视频生成且成片检查结束后，页面显示最终结果，监视脚本自动退出。

## 本地复现

本机用 Blender 5.3.1 和 Metal。将命令中的 python3 指向安装了 NumPy、SciPy、Numba、OpenCV 的解释器，并确保能找到安装了 drawtext 的 FFmpeg 和 ffprobe。单独打开打包的 Blender 文件即可查看和编辑室内模型。

在项目根目录执行下列命令。从旧工程重新组装会覆盖复排版工程。只想重新出图时可从已有复排工程开始。换工程或修改路线后，请给旧的 work/walk-v2 过程帧另存目录，避免续渲时混用。

```sh
export WALK_REVISION=v2
BLENDER="/Applications/Blender.app/Contents/MacOS/Blender"
SOURCE="renders/ground-walk/一层连续漫游.blend"
SCENE="renders/ground-walk-v2/一层连续漫游.blend"
"$BLENDER" -b "$SOURCE" --python-exit-code 1 -P tools/tour/reassemble.py
"$BLENDER" -b "$SCENE" --python-exit-code 1 -P tools/tour/check_layout.py
"$BLENDER" -b "$SCENE" --python-exit-code 1 -P tools/tour/clearance.py
VIEWS=plan SPP=64 "$BLENDER" -b "$SCENE" -P showcase/render_space.py
export VIEWS=wide,entry,reading,lift,gym,patio,island,return,lobby
PANO=0 SPP=48 "$BLENDER" -b "$SCENE" -P showcase/render_space.py
PANO=1 SPP=36 "$BLENDER" -b "$SCENE" -P showcase/render_space.py
AA=8 RES=900 "$BLENDER" -b "$SCENE" -P tools/tour/playblast.py -- 7 8646 8 smooth
python3 -B tools/tour/assemble_view.py
"$BLENDER" -b "$SCENE" -P tools/tour/stable_render.py -- 1 1080 master 32
python3 -B tools/tour/temporal.py master stable 1 1080 --resume
python3 -B tools/tour/score.py --walk
python3 -B tools/tour/walk_finish.py all
python3 -B tools/tour/check_walk.py
python3 -B tools/tour/review_layout.py
python3 -B showcase/build.py --portable
```
