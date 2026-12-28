---
name: trail-replay
description: 根据 COROS 高驰运动记录或本地 FIT 生成越野跑、跑步、徒步的 GPS 轨迹回放视频，含三维地形、山野小狐、CP 补给动作、仪表盘、实拍和完赛封面。适用于制作或重剪小狐回放和运动轨迹动画。单纯的运动数据分析无需使用。
---

# 山野小狐运动回放

先查看 VERSION。在安装目录用同一 Python 运行 scripts/doctor.py 检查依赖和字体。如为刚解压的源码，参考 README.md 安装。优先按用户指定的本地 FIT 制作，使用高驰时设 source 为 COROS。所有命令在用户项目的独立工作目录执行，避免在安装目录写入活动资料。

用户本次指定的素材、时长、比例和声音优先。默认横屏 1080p、30 fps，沿途照片每张 1 秒，每个 CP 和完赛动作各 2 秒，视频取精彩片段。保留真实数据，组别与实测距离分别显示。

1. 每场活动使用独立的 work 子目录。已有 FIT 可直接使用。涉及高驰时读 [高驰获取流程](references/coros.md)，定位正确的活动、分段和最新时间轴，逐项核对实拍数量。不要将私人文件、下载链接或路径写回 Skill。
2. 按 [配置与执行](references/config.md) 创建 race.json。模板见 [山野小狐默认值](assets/presets/mountain-fox.json)。照片中的食物由 Codex 查看缩略图后标记动作。没有实拍或 CP 时保留轨迹、仪表盘与领奖。缺失 GPS 时说明需要带定位记录的 FIT。
3. 用 scripts/replay.py 的 --preview 模式查看关键帧，核对组别、时间、里程、爬升、站点、照片、视频、镜头遮挡和总时长。发现冲突先调整配置。对严格时长优先缩短实拍剪辑或调节节奏，不静默丢弃素材。
4. 默认 audio_mode=both，交付无音乐版和运动配乐版。用户只要一种时，设 silent 或 music。预览输出中的 music_brief 根据项目、片长、CP 和领奖时间生成。用真实项目填写 event（如越野跑、路跑、徒步），按用户偏好填写 music_style。优先使用用户指定的本地授权音轨，否则按 [运动配乐与核验](references/config.md#运动配乐与核验) 用 Sound 插件的 audiogen:generate-audio 创作原创器乐。把可用音轨保存到本次工作目录，设置 music 路径。只需无音乐版时跳过配乐步骤。
5. 去掉 --preview 运行一次。以 JSON 中 videos 列出的实际文件为准，核对 decoded_frames、samples_checked、活动指标、实拍和领奖封面。双版须有 identical_video=true，分别链接无音乐版和运动配乐版，说明配乐风格。若只有无音乐版，明确告知缺失原因和 warning，不得把无声文件标为有音乐。保留既有成片。
