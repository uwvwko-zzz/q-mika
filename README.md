# q-mika · Mika 星月桌宠

[下载 Windows x64 便携版](https://github.com/uwvwko-zzz/q-mika/releases/latest/download/Mika-Windows-x64.zip) · [全部版本](https://github.com/uwvwko-zzz/q-mika/releases)

解压整个 ZIP，双击 **Mika.exe** 即可运行。右键换装、点播动作或打开设置。

## v1.3.1 · 换装和物理互动

![三套服装](media/v1.3/Outfits.png)

右键 Mika → 换装，可立即切换星月礼服、猫耳睡衣和冬季斗篷。也可在「桌宠设置 → 换装」里预览，再保存。升级时先退出旧版，解压到新目录，双击 Mika.exe。

拖动时 Mika 会摆动。快速甩出后碰到边缘会反弹，落地时会溅出星光。第一次触地就会播放落地或眩晕动作。摸头还会冒出爱心。

星月礼服沿用原版逐帧动画。两个新造型各有 32 个姿势，组合成 61 个动作，部分动作共用画面。新造型不需要额外下载。

### 添加自制皮肤

点击「打开皮肤文件夹」。以 kitty.png 为模板，另存为不同文件名，不覆盖原文件。图片必须是小于 32 MiB 的 2048 × 1024 透明 PNG，横排 8 列、竖排 4 行，每格 256 × 256，角色脚底在格内约第 218 像素处。关闭并重开设置即可选择，classic 为保留名。

| 行 | 从左到右的姿势 |
| --- | --- |
| 1 | 睁眼、半闭眼、闭眼、挥手、向左迈步、并脚、向左跑、向左飞 |
| 2 | 被拎起、下落、蹲下、坐姿、害羞、开心、跳跃、睡觉 |
| 3 | 打字、阅读、思考、奖杯、奶茶、蛋糕、游戏、月亮 |
| 4 | 星星、泡泡、魔杖、秋千、生气、眩晕、伸懒腰、捂脸 |

![换装面板](media/v1.3/Wardrobe.png)

## 桌宠设置

右键 Mika 选择「桌宠设置」，或双击通知区域的 Mika 图标。可以调整大小、活动间隔、随机动作、自动漫游、全屏隐藏和省电模式。修改后点击「保存设置」生效。「恢复默认」也需要保存。

右键托盘图标可隐藏、显示、归位或退出。隐藏时停止动画计时。全屏检测仅检查前台窗口边界，不抓取屏幕内容。省电模式降低刷新频率，可能跳过部分短动作帧。便携版使用压缩 WebP 帧，保留透明通道。请使用新目录解压，退出旧版后再运行新版。如需沿用偏好可复制旧版 settings.ini。

## 互动和星月魔法

- 连续摸头会让 Mika 害羞。快速点身体五次会触发跺脚。拖动后快速松手可抛出，停稳再松手则正常下落。
- 右键打开「互动」，可以点播追鼠标、爬窗口、窗边踢腿、边缘探头和吹泡泡。追逐时只有桌宠移动。
- Mika 优先选择顶部有空间的窗口。找不到合适窗口时，她会在屏幕左侧模拟攀爬。多显示器缩放比例不同时可能出现位置偏差。
- 右键打开「星月魔法」可体验流星雨、瞬移和月亮秋千。61 段动画包括左右方向和组合演出。
- 此版本调整了待机刷新频率，保留了移动和拖拽时的刷新速度。

从 [Releases](https://github.com/uwvwko-zzz/q-mika/releases) 下载 **Mika-Windows-x64.zip**，全部解压到可写目录后双击 **Mika.exe**。保留同目录的 Mika.dat、Mika.ico、skins 和 _internal 文件夹。无需安装 Python 或 FFmpeg。首次启动时，Mika 会在主屏右下角挥手。程序在本地运行，不读屏、不联网，也不设置开机自启。位置、大小和随机播放开关保存在同目录的 settings.ini。

![桌宠设置](media/v1.3/Settings.png)

![动作展示](media/archive/Gallery.png)

### 构建便携版

在 Windows x64 上安装 Python 3.12，进入源码目录，使用 PowerShell 运行 `./package.ps1`，完成后运行 `python ship.py`。便携包、源码包和 SHA-256 校验文件会保存在 release/v1.3.1 目录。构建会检查视频和帧包脚本的修改时间，必要时重新生成 Mika-v12.dat 并复制为便携版的 Mika.dat。源码包不含演示视频与中间绿幕视频，可运行下方脚本重新生成。

### 发布到 GitHub Releases

1. 把版本号改到 `ship.py` 的输出目录、`controls.py` 的标题，以及 README、Portable.md、项目导航.md 里的版本说明。
2. 运行 `python publish.py --build --notes "本次更新内容"`：先构建并打包，再提交推送、打标签 `v版本号`，上传 `Mika-Windows-x64.zip`、`Mika-Source.zip`、`SHA256SUMS.txt` 并正式发布。
3. 已有发布文件时直接运行 `python publish.py` 即可补传或重传资产；加 `--draft` 只上传不发布，加 `--commit "说明"` 会自动提交当前改动。

脚本从 git 凭据管理器或 `GITHUB_TOKEN` 环境变量读取 GitHub 令牌，无需安装 `gh`。

| 操作 | 效果 |
| --- | --- |
| 左键单击 | 点头部触发摸头，点身体轮播抱星、连跳、挥手、打哈欠 |
| 按住左键拖动 | 拎起后随鼠标晃动，放开后向当前屏幕工作区底边下落 |
| 滚轮 | 以脚底为基准缩放 |
| 右键 | 分组点播，独立开关随机小动作与自动漫游，回到右下角或退出 |
| 不操作 | 待机眨眼，默认约 14 至 28 秒尝试随机动作或漫游。深夜增加犯困权重，饭点增加饮食权重。鼠标靠近时按左右方向歪头 |

移动时在同一屏工作区边界转身，飞行结束后下落。想固定位置可关闭自动漫游。首次启动需要几秒预载，完成后才能点播。历史演示保存在 media/archive。61 个片段包含左右分别编码的走、跑、飞。新增日常表情以单幅关键姿势配合起收、停顿或特效为主。玩游戏的道具是掌机。

## 文件

- media/archive 中的 Mika-preview.mp4 是深色背景演示，contact.png 是深浅背景抽帧对照。
- clips 中的 61 个 576×576、24 fps、VP9 Alpha WebM 是构建帧包的源动画，便携版从 Mika.dat 按需读取画面。部分普通视频播放器会把透明区域显示成黑色，桌宠用 libvpx 解码透明通道。
- green 中是 1024×576、24 fps 的绿幕原片。为保留细线，使用无损 H.264 RGB 编码，建议用 FFmpeg 或 VLC 打开。
- source 内保留绿幕母图、三视图和 12 张由 GPT 绘制的八格动作图。待机眨眼与睡觉共用一张图。采用关键帧逐格播放，跳跃使用抛物线位移，星光和睡眠符号由程序绘制。动画没有音轨。
- pet.py 是独立桌宠。只需启动程序和 clips 目录即可播放，未接入 AI 聊天或系统监控。

## 开发和重新生成

在 small 目录内执行。当前电脑已具备所需环境。换电脑可用 Python 3.12 安装 PyQt5 和 imageio-ffmpeg，重新生成还需 numpy、opencv-python。启动脚本优先使用当前电脑的 Anaconda，也可以直接运行 python pet.py。

```powershell
python tools/outfits.py
python tools/build.py
python tools/extra.py
python tools/v11.py
python freeze_frames.py
python tools/show11.py
python tools/gallery.py
python tools/preview.py
python pet.py --check
python tools/test_pet.py
python tools/test_outfits.py
```

只重做单个动作可以使用 `python tools/outfits.py
python tools/build.py star`。帧序和停留时间在 tools/build.py 的 tracks 中，单位为帧，结束帧不含在内。修改角色时应保持动作图为四列两行、每格一个全身、纯绿背景，必要时调整切图面积阈值和站姿锚点。测试脚本使用离屏窗口，不改变桌宠的保存位置。
