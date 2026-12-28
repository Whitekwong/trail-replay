# 配置与执行

使用安装时的 Python 解释器。执行 scripts/doctor.py 检查依赖、中文字体和 H.264 编码。Windows 默认优先使用 Codex 内置解释器。macOS、Linux 可用 python3。个人配置位于 ~/.config/trail-replay/settings.json，可覆盖模板的方向、分辨率、帧率、事件时长、配乐开关和风格、时区与随机种子，活动文件中的同名字段优先。source 可填 COROS，默认显示 FIT。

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
  "orientation": "both",
  "audio_mode": "both",
  "music": "sport.wav",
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

## 画面方向

默认 orientation=both。resolution 的长短边决定清晰度，orientation 决定实际方向。默认 1080p，也可用 [1280,720] 导出 720p。升级前仅靠 resolution 指定单个方向的配置，请补充 orientation。用户只要一个方向时设置 landscape 或 portrait，输出名沿用原规则。

请求 output.mp4 并保持两项默认值时，每个方向单独生成领奖 JPG 和校验 JSON，四支视频分别为 output_横屏_无音乐版.mp4、output_横屏_运动配乐版.mp4、output_竖屏_无音乐版.mp4、output_竖屏_运动配乐版.mp4。单一音频模式下，双方向输出 output_横屏.mp4 与 output_竖屏.mp4。全部目标文件会在渲染前检查重名。

竖屏使用独立地图取景和缩放，实拍出现时将小狐移到左侧。按 1080×1920 设计，主要文字位于 x≈60–895、y≈145–1540，给互动按钮和发布文案留出空间。此范围是排版选择，不能保证每个客户端或展开后的文案都不遮挡。使用同一份运动数据、预览时间轴与本地音轨，核对两份报告的帧数、动作和实拍时间。

## 运动配乐与核验

| audio_mode | 仅选一个方向时请求 output.mp4 的结果 |
| --- | --- |
| both（默认） | output_无音乐版.mp4 和 output_运动配乐版.mp4 |
| silent | 只有 output.mp4，无音轨 |
| music | 只有 output.mp4，含背景音乐 |

各模式另存一张 output.jpg 和一份 output.json。同层级优先使用 audio_mode。兼容旧配置 music_enabled=false 对应 silent，true 对应 music。单次活动设置优先于个人设置。

1. 查看预览中的 music_brief。根据真实项目选节奏，越野跑突出鼓点、贝斯和短吉他乐句，路跑保持清晰稳定的步频，徒步使用轻打击乐与开阔的旋律。风格和速度服从用户要求。无需把活动名称、GPS、照片或其他个人信息传给音乐工具。
2. 没有指定本地音轨时，使用 Sound，按实际片长四舍五入到 0.1 秒生成原创无人声器乐。按音乐起伏选取关键补给站做轻巧停顿，最后冲刺逐步增强，领奖落重拍，留尾音。长片按 Sound 技能的时长限制分段或续写。检查尾段是否过早静音、节拍是否贴合冲线，必要时剪辑已生成音轨。
3. 把本地 WAV、M4A 或 MP3 路径写入 music。命令行只处理本地文件。FFmpeg 复制视频流，按成片长度截取或循环音频并淡入淡出。检查循环衔接。只需要无音乐版时不读音频。双版模式下音乐缺失、近乎静音或解码失败，保留无音乐版及报告。仅配乐模式出错则报错。
4. 预览只输出关键帧和计划。正式导出检查解码、帧数、规格和关键画面，检查无音乐版没有音轨、配乐版音轨可听且时长匹配，并比对两版视频流的 SHA-256。听取实际成片，确认节奏、音量和结尾。不要覆盖旧文件。
