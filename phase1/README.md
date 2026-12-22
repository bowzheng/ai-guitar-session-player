# 演奏谱与 MIDI 约定

标准调弦，固定 4/4，40–240 BPM。每小节 16 格，可插空格。D/d 下扫，U/u 上扫，大写重音。m/M 只闷弹最低发声弦，x 左手死音，- 没有新动作。默认延续至下一动作之前，gateMs 限制最长时值，spreadMs 指扫过整组弦的名义时间。两次演奏使用不同种子控制动作时间、速度和扫弦宽度。相同输入和种子可重现。

自动指法支持大、小、5、7、m7、maj7、sus4、9、m9、13 和弦，用六弦、五弦根音的常用指型按全段把位移动成本选择。转位或特殊指法可用 fretsLowToHigh 逐弦指定，从低 E 到高 E，null 跳过。未做完整的人体工学判定。单音见 lead.json，notes 每项依次为弦号（1 是高 E）、品、起始格（从 0 起）、持续格数、动作、可选半音量。支持 pick、hammer、pull、slide、bend、vibrato。击勾滑须紧接同弦前音。

## 与 Logic 配合

左右 WAV 是独立 48 kHz / 24 bit DI，放到两个同起点的单声道轨，再各自加效果器。Stereo_DI 是两轨直接合并的预览。新谱按其 BPM 调工程速度，保留最后一小节衰减。使用 Logic 界面完成导入和并轨。命令只负责乐谱、MIDI 和干声，尚无 AU 或后台 Logic 控制。

同名 JSON 存储实际指法和事件。字段顺序为低到高弦索引 0–5、品、起拍、时长（拍）、力度、掌闷、死音、起音类型、推弦半音、上扫、揉弦半音。grm 是上游 Song 文本。MIDI 为格式 0，每拍 960 tick，低至高弦用通道 1–6，RPN 0 表示推弦范围 ±12 半音。CC20 表示普通 0、死音 1、连奏 2、滑音 3，CC21 掌闷，CC22 上扫，CC23 揉弦幅度乘 32。这些 CC 需配套解释。普通音源只保证可编辑音符，不会自动还原物理技法。改奏法后用源谱重渲染。

GRM Guitar 63ea7aca608fb39ff428171a35c2d0a17b5d99d1 和 cppgrm 385ae0d51170c29705c078cb91f15f8aae4e6093 来自 github.com/innermost47，见各自 LICENSE。新增编排器与封装按 AGPL-3.0-or-later 提供。

协议 v1.0 的新增技法、开关音、弯音与回放规则见 MIDI.md。

## Phase 2 首批现有 GRM 奏法

见 expression.json。每小节的 palmDepth 可为 0–127 整数或逐格 16 个整数，只作用于 m/M。0 表示仍弹最低弦但解除制音，省略默认 127。单音示例 [2,10,0,7,"prebendRelease",2] 表示第二弦第十品预推全音再释放，另有 bendUp 和 bendRelease。触弦泛音 [3,0,0,5,"touch",3] 与捏弦泛音 [3,7,5,5,"pinch",5] 的最后一个数是目标分音序号。部分事件在原 11 个字段后附加对象，使用 depth、partial 或 shape 表示扩展。更多细节见 MIDI.md。

## Phase 3 · 演奏力度和换把

已有 JSON 谱面保持原行为。play.py 的 --style funk 默认采用 C 版（feel funk、compact、偏好第 7 品、humanize 1）。--style rock、verse、chorus 默认采用 Rock B 的演奏设置。--feel legacy 恢复旧版演奏，写入 JSON 时省略 feel。新写 Blues 主音谱使用 preferences.json 的 bluesDefaults。rock_b.json 和 blues_b.json 保留两次 B 版试听的完整演奏谱，使用 player.py 直接渲染。可单独选指法，或用 feel 开启风格。参数可写入 JSON 顶层，命令行会把设置保存进 score.json。

| CLI | JSON | 作用 |
|---|---|---|
| --feel | feel | funk 强调二四拍和短死音，rock 突出强拍与闷奏，blues 在弱位略晚入拍，hard 采用 B 版拨弦力度规则 |
| --humanize | humanize | 0–1，设定 feel 后默认 1。0 恢复原有时序、力度与指法，独立指定的 voicing 仍然生效 |
| --timing-ms | timingMs | 0–30，额外延后量上限。设为 0 仍保留原有的扫弦时间差和随机种子 |
| --voicing | voicing | legacy 原指型，compact 紧凑高弦组，full 低弦根音。funk 默认 compact，其余风格默认 full |
| --position | position | compact 或 full 的偏好把位 0–19。精确指定时使用每小节的 fretsLowToHigh |

16 格节奏增加 A/a，按格子奇偶自动下上扫，空拍仍计数，大写加强。D/d、U/u 保持指定方向。! 截止本小节前一个扫弦或闷奏，不增加拨弦事件，- 留出自然衰减。单音 notes 的停顿由音长决定。人性化会按风格调节扫弦时值，长距离换把前提前释放，并让同一个时间点的音头、音尾一起移动。不会自行增加旋律、伴奏或后期动态处理。

自动指法在标准调弦的相邻弦组选取相差不超过三品的按法，按横按简化估算手指数。每小节保留至多 24 个低代价候选，全段优先减少手位移动、保留同弦同品。compact 可用无根音 13 和弦，带 M/m 的自动指法始终把根音放在最低发声弦。手填指法优先。此模型不模拟手型大小，单音旋律仍使用指定的弦和品位。

复现 Hard Rock B 版时，把 hard_b.json 用 player.py 渲染到新目录，再用 vg_midi.py 回放 Left.mid，取 Replay.wav。B 版的准绳是 MIDI 回放，原始谱渲染与 MIDI 量化后的音频可能略有不同。hard 只复用力度和拨向规则，B 版的低弦回应和双音推弦写在谱中。

### 按需收音
小节的可选字段 `"chokeSteps": [5,11]` 仅让第 6、12 个十六分格起奏的音在 Note Off 时迅速止弦。起点按格向下取整，扫弦错开几毫秒时同样有效。省略或留空即维持自然释放。休止前要按谱设置时值。单音 palm、dead 分别对应掌根闷音和无固定音高的敲弦。手写 notes 的时值可跨小节，不能越过全段末尾或与同弦后音重叠。velocities 可按 notes 顺序指定 1–127。
使用 AU 或 phase4/render_midi.py 回放快速止弦。旧版 engine 的离线 WAV 保持原有释放方式。
