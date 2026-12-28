# 山野小狐 · Trail Replay

把一条带 GPS 的 FIT 轨迹变成越野跑回放。小狐沿山脊跑过补给站，在终点跳起领奖。照片和实拍短片按运动时刻出现，底部同步显示配速、心率和海拔变化。

[竖屏配乐演示](https://github.com/Whitekwong/trail-replay/releases/download/v1.2.0/trail-replay-portrait-sport.mp4) · [横屏配乐演示](https://github.com/Whitekwong/trail-replay/releases/download/v1.2.0/trail-replay-landscape-sport.mp4) · [下载 v1.2.0](https://github.com/Whitekwong/trail-replay/releases/tag/v1.2.0) · [配置参数](references/config.md)

<img src="examples/portrait.jpg" alt="松风 10K 竖屏领奖画面" width="26%"> <img src="examples/preview.jpg" alt="松风 10K 横屏领奖画面" width="69%">

示例使用程序生成的地形和模拟数据。源码包不附带真实运动记录、个人照片、账号信息、系统字体或音乐。

默认输出横屏和竖屏，各有无音乐版与运动配乐版。两个方向共用时间轴和音乐，各自单独取景。竖屏为抖音、视频号等短视频场景预留了顶部、右侧和底部的界面空间，发布前可用手机预览确认实际遮挡。

| 方向 | 无音乐，方便二次剪辑 | 运动配乐，适合直接观看 |
| --- | --- | --- |
| 竖屏 9:16 | [1080×1920](https://github.com/Whitekwong/trail-replay/releases/download/v1.2.0/trail-replay-portrait-silent.mp4) | [1080×1920](https://github.com/Whitekwong/trail-replay/releases/download/v1.2.0/trail-replay-portrait-sport.mp4) |
| 横屏 16:9 | [1920×1080](https://github.com/Whitekwong/trail-replay/releases/download/v1.2.0/trail-replay-landscape-silent.mp4) | [1920×1080](https://github.com/Whitekwong/trail-replay/releases/download/v1.2.0/trail-replay-landscape-sport.mp4) |

## 在 Codex 中安装

把发布页的 ZIP 交给 Codex，或在有仓库访问权限时发送下面的请求。

> 请从 Whitekwong/trail-replay 的 v1.2.0 安装山野小狐 Skill。用安装脚本检查中文字体和视频编码，成功后用虚构路线跑一次演示。

首次安装需 Python 3.10 或更新版本、pip 和中文字体，推荐 64 位 Python 3.12。安装器只在当前用户的 Codex Skills 目录放置代码和独立依赖。源码包首次安装需要网络。Windows x64 离线包自带 Python 3.12 对应的依赖轮子，仍需要本机有 Python 3.12、pip 和中文字体。

## 手动安装

解压文件，在含 install.py 的目录中执行。Windows PowerShell 优先使用 Codex 自带的 Python，再尝试系统 Python。

~~~powershell
.\install.ps1
~~~

也可以直接使用 Python 启动，适用于 PowerShell 限制脚本执行的电脑。

~~~powershell
py -3.12 -B -X utf8 install.py
~~~

macOS 或 Linux 上运行以下命令。若系统没有中文字体，请先安装 Noto Sans CJK，或将环境变量 TRAIL_REPLAY_FONT 设为可用中文字体的绝对路径。

~~~sh
sh install.sh
~~~

安装器会打印安装位置和解释器路径。默认安装到 ~/.codex/skills/trail-replay，若设置了 CODEX_HOME 则使用该目录下的 skills。Windows x64 已实测。macOS 和 Linux 提供安装入口和字体查找逻辑，尚未在实机上验证。

## 制作视频

在新会话中输入任一请求。若没有出现该 Skill，重启 Codex 后再试。

> $trail-replay 用我上传的 FIT 制作山野小狐回放。同时出横屏和竖屏，照片每张一秒，冲线时音乐更有力量。

> $trail-replay 从已连接的 COROS 导出我昨天越野跑的 FIT，核对最新实拍时间轴，只要 60 秒竖屏配乐版，适合发视频号。

使用本地 FIT 可跳过 COROS。高驰查询需要使用者自己连接账号。配乐需要可用的 Sound 插件或本地授权音轨，命令行本身只做音视频合成。要用本地音轨，请在 race.json 中加入 `"music": "sport.wav"`。缺少有效音乐时默认保留两种方向的无音乐版并提示。只要一个方向可设置 `"orientation": "portrait"` 或 `"orientation": "landscape"`。只要一种声音可设置 `"audio_mode": "silent"` 或 `"audio_mode": "music"`。

无 Codex 时也能运行。下列命令中的 python 请替换成安装时打印的解释器。路径示例以默认安装目录为准。示例脚本在解压后的源码包中运行。

~~~powershell
$skill = Join-Path $HOME '.codex/skills/trail-replay'
python -B -X utf8 "$skill/scripts/doctor.py"
python -B -X utf8 examples/demo.py demo.mp4 --skill-dir "$skill"
python -B -X utf8 "$skill/scripts/replay.py" race.json output.mp4
~~~

制作自己的视频时，复制 [示例配置](examples/race.example.json) 为 race.json，替换 FIT 路径、名称和组别。地形服务会看到所请求的瓦片区域，离线制作需另备覆盖路线的 [DEM 缓存](references/config.md)。结果包括 MP4、完赛封面 JPG 和校验 JSON。虚构演示默认静音，给 demo.py 追加 `--music sport.wav` 即可同时生成四版，追加 `--orientation portrait` 可仅制作竖屏。使用新的输出名以保留旧成片。

## 偏好和升级

可将 [偏好示例](examples/settings.example.json) 复制到 ~/.config/trail-replay/settings.json。单次活动设置优先于个人偏好，最后使用内置默认值。个人文件放在项目和安装目录之外。

升级时解压新版本，在新目录执行 `python install.py --upgrade`。安装器先检查新版本，再将原目录备份到 skills 同级的 trail-replay-backups 目录。安装检查失败时保留原版本。需要恢复时，将当前目录移到 skills 之外，把相应备份移回 skills/trail-replay，重新运行 doctor.py。

## 数据和分享

- GPS 缺口按时间插值，累计爬升按 FIT 总爬升校准。缺少可靠的 GPS 时停止。当前处理单项活动，不支持跨日期变更线的路线。
- 共享输出前请检查起终点、地名、脸部和运动数据。发布仓库和安装包只使用虚构示例。个人资料、下载签名和真实成片请存放在仓库之外。
- 随附的 Python 依赖分别遵循其上游许可。项目没有附加开源许可。请在你获得的授权范围内使用和分享。

## 开发验证

在安装好 requirements.txt 的环境中运行 `python -m unittest discover -s tests`。虚构路线演示可独立检查动画、编码和全片解码。正式发布前还应验证一次全新安装和升级。
