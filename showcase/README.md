# 走进视频，再拍一遍

## 首次检出

从 Git 克隆后，在项目根目录运行以下两条命令，用 Python 3 标准库从 GLB 重建离线模型缓存，并生成展示页数据。

```sh
python3 -B tools/ground/publish.py --complete
python3 -B showcase/build.py
```

然后打开根目录的 `index.html`。讲稿原文和包含讲稿的导出文件仅保存在本地。缺少 `showcase/talk.txt` 时，页面会隐藏讲稿按钮，七屏演示仍可使用。完整场景的 Blender 文件和压缩包需要另外生成。

## 演示内容

[完整演示](../index.html)从项目根目录直接打开。顶部“项目资料”保留原片参考、分层校准稿、全屋图册、补图对照、模型库和运镜复核入口。开场播放原片，最后一屏播放 Blender 漫游。外部原帖需联网，七屏展示均可断网运行。

外出面试可以只带[离线单文件](../面试材料/走进视频-离线演示.html)和[五分钟口播稿](../面试材料/北大AI创业训练营-五分钟面试稿.docx)。单文件内嵌约 2 分 25 秒的原片、四个区域的分层俯视图和室内概念图、组装阶段的四个全景机位、74 张单品补图和 180 张实拍局部图、27 件可交互的三维模型、灰模运镜预演及一层写实成片。两版都能拖动模型和缩放。完整版加载原始贴图并提供 Blender 与 GLB 下载，单文件版保留原始网格，单张贴图的长边最多为 1024 像素。

## 现场操作

- 第一屏自动静音播放 @ni尤珍 的[原片](../villa-concept/方案A/原片参考/原片.mp4)。点击画面或按空格播放、暂停。视频下方显示当前时间和总时长，可点击或拖动进度条跳转。扬声器按钮可切换原声，圆形箭头从头播放。翻到其他章节时原片会自动暂停。原来的 145 张逐秒截帧保留在完整版的“项目资料”里。
- 用左右方向键翻页，F 切换全屏，N 展开或收起讲稿。Home 回到开场并重置演示。点击左上角的 A 宅也能重置。
- 第 2 屏先展示全屋概念。点卡片或按 1、2、3、4 分别切换到一层与后院、地下客厅、书房夹层、二层套房。点图放大，左右键换图，Esc 退出大图。按 0 回全屋。一层另附中文平面标注。
- 第 3 屏的 74 张补图连续平铺。用鼠标滚轮、触控板或拖动右侧滑块浏览。顶部按楼层跳转，第一张为 G020 餐椅。点开任意单品能看实拍、补图说明和 ImageGen 原始英文提示词。详情中用左右方向键换图，Esc 关闭并保留原来的浏览位置。中文指令根据项目材料整理。
- 第 4 屏在常规桌面尺寸下默认平铺 27 件模型。用“大图浏览”放大网格，用右侧滑块浏览。按房间筛选后，点“全部”恢复全库。拖动卡片可以原地旋转，点开可以放大、缩放、自动旋转或切换正面、背面和参考图。餐椅、换鞋凳和豆袋椅还可以查看初稿。
- 第 5 屏点缩略图也能打开三维模型。“环看一层场景”可以切换原工程的餐桌、玻璃门、后院和阅读角四个机位。左右拖动可环看，无法启用 WebGL 时显示相应的透视图。
- 第 6 屏自动循环播放 36 秒灰模视频，平面图、路线、镜头朝向和进度条同步更新。点画面或按空格暂停与继续，点圆形箭头重播。也可点地名跳转或拖动进度条。打开灯光对照图时，运镜会暂停，关图后恢复此前的播放状态。离页自动暂停，重新进入时从玄关开始。
- 第 7 屏自动播放一层写实成片，默认静音，点击视频的扬声器可开启配乐和环境声。可切回灰模预演对照。

## 补充成片与修改讲稿

第 7 屏打开“指令与复核”，点“试播本地成片”选择文件。本次打开期间可在灰模和选入的视频之间切换，文件留在设备上。

目前已接入 `renders/ground-walk/一层-RoomTour.mp4`。若要换片，可将新版本另存到 `renders/ground-walk/RoomTour.mp4`。修改 [talk.txt](talk.txt) 中的演示词和 [build.py](build.py) 中的时间提示后，在项目根目录运行以下命令。第一条用 Python 标准库更新完整演示的数据和离线单文件。第二条使用安装有 python-docx 的 Python 环境更新 Word 讲稿。重新生成会覆盖对应输出，请保留手动改写的版本。

```sh
python3 -B showcase/build.py --portable
python3 -B showcase/make_doc.py
```

图库与制作数据来自 `catalog/data.js`、`catalog/viewer/library.js`、`references/*/generated/prompt.json` 和 `assets/checks.json`。运镜页的示意图使用修订后的一层平面。原工程相机坐标见 `renders/ground-walk/route.js`。计时见 `work/ground/G020/record.json`。

## 分层概念与运镜

[第 2 屏](../index.html#space)只展示 AI 辅助的概念布局和室内概念图。图目见 [concepts.json](concepts.json)。[一层俯视图](../villa-concept/方案A/原片层级校准稿/01-一层与后院俯视-修订.png)和[一层平面标注](../villa-concept/方案A/原片层级校准稿/布局示意/一层-修订.svg)采用同一朝向，后院在上。楼梯与电梯相邻，玄关和健身房整体右移，玄关位于下方中间，健身房在右下角。实测尺寸待核对。

第 5 屏全景、第 6 屏灰模视频和第 7 屏成片沿用制作时的 Blender 工程。第 6 屏使用修订后的概念图展示动线，由 [concept_route.py](concept_route.py) 按原视频时间重标前 18 秒的示意点，之后与原工程轨迹接合。此示意图只用于讲解，穿模检查仍以[原工程复核页](../renders/ground-walk/index.html)为准。

全景机位见 [space_views.json](space_views.json)。[渲染脚本](render_space.py)在内存中设置原工程的机位，文件中保留原来的俯视机位作为历史记录。重做全景时使用 `VIEWS=wide,island,return,reading`，透视图额外指定 `PANO=0`。更新后重新运行 `showcase/build.py --portable`。

## 补图资源

主件清单来自 `catalog/data.js`，每张补图的输入文件和英文提示词来自 `references/<编号>/generated/prompt.json`。完整版弹窗直接读取原始 PNG。离线版将原图和局部参考转换为带透明通道的 WebP 网页预览。需要更新预览时，使用安装了 sharp 的 Node 环境执行 `node showcase/encode_gallery.cjs`，再重新打包。没有预览文件时，打包程序会退回使用对应原图。

## 模型库

[建模页](../index.html#model)复用项目内的 [model-viewer 查看器](../catalog/viewer/LICENSE.txt)，无需联网。为控制显存占用，网格里显示每件模型的实际渲染图，开始拖动或点开才载入对应的 GLB。浏览器无法启用三维渲染时，仍能切换主视图、侧上方、背面和补图。

更换模型后，先同步 `catalog/viewer/library.js` 和 `catalog/viewer/mesh/`，再用安装有 sharp 的 Node 环境运行 `node showcase/encode_meshes.cjs`。它会把模型的网格与压缩后的贴图打进独立的 GLB，做 gzip 压缩后保存在 `showcase/media/meshes/`。最后运行 `python3 -B showcase/build.py --portable` 重打包。单文件在本机逐件解压，需要浏览器支持 WebGL 2 和 DecompressionStream。
