# 配置与执行

使用安装时的 Python 解释器。执行 scripts/doctor.py 检查依赖、中文字体和 H.264 编码。Windows 默认优先使用 Codex 内置解释器。macOS、Linux 可用 python3。个人配置位于 ~/.config/trail-replay/settings.json，可覆盖模板的分辨率、帧率、事件时长、配乐开关和风格、时区与随机种子，活动文件中的同名字段优先。source 可填 COROS，默认显示 FIT。

在当前工作区的 PowerShell 中执行。输出路径相对于当前工作区，配置内的素材路径相对于配置文件所在目录。

~~~powershell
$py = Join-Path $HOME '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
$skills = if ($env:CODEX_HOME) { Join-Path $env:CODEX_HOME 'skills' } else { Join-Path $HOME '.codex/skills' }
$entry = Join-Path $skills 'trail-replay/scripts/replay.py'
& $py -B -X utf8 $entry work/race/race.json work/race/preview.mp4 --preview
& $py -B -X utf8 $entry work/race/race.json outputs/越野回放.mp4
~~~

以下示例用虚构赛事名和相对路径。只有 name 和 fit 是必填项，另需选择地形来源和音轨策略。

~~~json
{
  "name": "山径",
  "category": "30K",
  "event": "山径挑战赛",
  "location": "山谷公园",
  "fit": "activity.fit",
  "fetch_terrain": true,
  "utc_offset": 8,
  "laps": "laps.json",
  "music_enabled": false,
  "media": [
    {"path": "01.jpg", "seconds_at": 500, "title": "林间小道"},
    {"path": "02.mp4", "seconds_at": 2350, "title": "补给站", "trim": 2, "seconds": 3, "action": "water"}
  ]
}
~~~

- 先对照 FIT 起点、当地日期和 COROS 记录，以 utc_offset 表示当地相对 UTC 的小时数。name 用简短地名，category 是报名组别，event、location、device 均可省略。不要虚构设备或地点。
- 已有地形用 dem 指向 npz，包含 dem 海拔米矩阵、base 左上角瓦片坐标和 zoom（旧缓存缺省 12）。否则 fetch_terrain=true 从 AWS 的 Terrarium 公共高程服务下载覆盖路线的 4×4 瓦片。外部服务可见粗略瓦片区域，不上传轨迹文件。首次下载需要网络，离线用同一区域缓存。不同活动不要共用输出目录。
- resolution 支持 [1920,1080]、[1280,720] 和相应竖屏。fps 为 10 至 60 的整数。duration 取 auto 或总秒数，包含 1.5 秒片头、1.6 秒片尾、每个事件和至少 5 秒移动时间。photo_seconds、video_seconds、action_seconds 默认为 1、3、2。
- media 是全部本地照片与视频的列表。每项用 seconds_at 表示距起跑秒数，或 time 表示带时区的 ISO 时间。title 为可选短标题，视频的 trim 为起始秒，seconds 为剪辑时长。支持常见 JPG、PNG、MP4、MOV。实拍默认静音，竖横屏素材等比显示。为保持帧数及可读性，照片和动作按事件依次展示。动作优先采用明确指定值，再选相距 30 分钟内最近站点的实拍提示，其余按活动时间作种子抽取，可用 seed 固定复现。
- checkpoints 可替代 laps，例如 [{"seconds":2300,"name":"CP1山谷","action":"noodles"}]，不含终点。action 支持 water、noodles、chicken、nap、tired。只有终点自动领奖。心率、海拔缺失时隐藏或标记，GPS 空缺按时间插值，累计爬升依据高度正向变化按 FIT 总爬升校准。单次活动 FIT 需要有效 GPS，不支持跨日期变更线的路线和多项运动合并文件。
- 音乐启用时 music 指向本地音频。FFmpeg 按成片时长循环或截取并淡入淡出。无需配乐时用 music_enabled=false。music_style 用作 Codex 创作提示。预览阶段无需音轨。
- 预览只生成关键帧 JPG。正式输出 MP4、领奖 JPG 和不带下载链接的核验 JSON。脚本检查素材实际出帧数、全片解码、音轨存在性（启用时）、画面规格、各段中间帧。若中断，使用新文件名重试。
