# Phase 4 · Virtual Guitar AU 与选段验证

## 选段与回放

Chinese Football《夏日限定女朋友》按用户提供的三张总谱与修订制作 B 版。参考[乐队录音](https://chinesefootball.bandcamp.com/track/summer-limited-girlfriend)。118 BPM、4/4。仅制作四段，合计 65 小节，约 132.2 秒。间奏直接接副歌，略去原曲中间部分。节拍和部分鼓花、低音走向、力度、弦间时差及推弦形状为人工估计，未与原始分轨逐音校准。

| 段落 | 原谱 | 工程 |
|---|---|---|
| 前奏 | 1–17 | 1–17 |
| 主歌 | 18–33 | 18–33 |
| 副歌 | 34–49 | 34–49 |
| 间奏 Solo | 76–91 | 50–65 |

媒体盘 Takes/Phase4-03/Summer 含合并文件和各段独立文件。Summer-VG.mid 保留逐弦 CC、弯音与力度。Summer-Edit.mid 用常规通道方便选音，省去逐弦控制。Band.mid 只有鼓和贝斯。Lead.mid 和 Rhythm.mid 是 VG 单轨版。四段单独生成会有少量人性化时差。打开四轨文件后，将吉他轨的 MIDI Out Channel 设为 All，每把吉他用一个 Virtual Guitar 实例，音源列表在 AU Instruments → Bow Zheng。音色链在 Logic 内单独添加。切勿把所有弦合到通道 1。

## AU 安装与验证

在 macOS 14 或更高的 Mac 上使用 Command Line Tools、支持 C++23 的 clang 和 Python 3.9+。构建产物只面向当前架构。先运行 bash install.sh 安装本机技能并执行回归测试。插件安装是独立步骤。将 TAKES 指向 SSD 上的媒体目录。

```bash
export TMPDIR="$TAKES"
bash phase4/au/build.sh "$TAKES/AU-build" --install
auval -v aumu Vg04 BwZg
```

默认下载 Apple AudioUnitSDK 1.4.0 固定提交。离线构建可先把备份的 AudioUnitSDK.tar.gz 放进空构建目录。用户目录内的组件使用本机临时签名。首次安装后若未显示，请保存进行中的工程后重开 Logic。支持 44.1 / 48 kHz，单声道或双声道相同的拾音器信号。Phase 4 原版界面使用宿主通用控制，只提供 Pickup output 增益。当前源码构建的是带独立面板和键盘输入的 [Phase 5](../phase5/README.md)。尚未在另一台实体 Mac 上测试。

本机 Apple auval 返回 0。直接载入 AU 测试了 44.1 / 48 kHz × 128 / 256 帧、参数存取、复位与重复播放。每组 38 次 Rock 的输出均与实时处理器一致。对比的是同一采样率和块长度。重复测试不代表真实设备连续回放。

## 选择性制音

chokeSteps 默认空。比如某小节仅在第 6、12 个十六分格收音，写入 `"chokeSteps":[5,11]`，按谱缩短这两次起音的时值。CC72 / 释放力度约定见 [MIDI](../phase1/MIDI.md)。主歌前八小节保留两处升 C，只改节奏吉他 27 次扫弦中的 66 个弦音。其他 126 个音长度保留。间奏节奏吉他没有快速收音。可用下列命令仅改一个音。音符序号从 1 开始。

```bash
python3 phase4/edit_midi.py Rhythm.mid --note 2 --choke on --length 240 --out Short.mid
python3 phase4/edit_midi.py Short.mid --note 2 --choke off --out Natural.mid
python3 phase4/render_midi.py Short.mid Short.wav
```

取消快速收音不会自动延长音符。需要同时改时值时使用 --length。保存原文件便于比较。旧版 player.py 输出的 WAV 不会处理快速止弦，保留其 MIDI 后用 AU 或 render_midi.py 回放。

## 第二轮 · B2

SSD 的 Takes/Phase4-02 存放第 18–25 小节。第 18、19 小节的主音末音保留 A4。根据用户指正和公开录音右声道的约 556 Hz 峰，节奏吉他最后一个双音改为 A4 与 C♯5。第 20 小节第二个双音下声部回到 D4。第 22–24 小节主音结尾延后一个十六分音符，调整短休止和力度。两轨分别有 63 和 192 个弦音。力度为编配估计。

B2Drive.logicx 的第 1–8 小节用 Brit and Clean，第 9–16 小节用 British Invasion。两套吉他都经过 Logic 处理，以 −26 和 −27 LUFS 分别匹配主音与节奏吉他，再在 Logic 与 Punchy Bottom 和 SoCal Kit 混合。效果测试副本的节拍声已在分轨阶段用静音尾段相减消除，最终工程节拍器关闭。最终并轨 B2Drive.wav 两段均为 −19.2 LUFS。工程内鼓贝斯是 MIDI，吉他是音频。Summer-B2.mid 是便于钢琴卷帘编辑的四轨副本，吉他省略逐弦控制器。普通 MIDI 导出不自动恢复技法。

用下列命令调整逐弦 MIDI 的第 10 个音，重建干声。保留原通道和 CC，音高须在当前弦的有效品位内。改时值使用 --length，单位为 tick，改音高使用 --pitch。连奏须与前音紧接，推弦时值通过源谱调整。源谱小节的 velocities 数组按 notes 顺序逐音指定 1–127 的整数。未提供时仍使用原有力度规则。

```bash
export TMPDIR="$TAKES/Phase4-02"
python3 -B phase4/edit_midi.py "$TMPDIR/Rhythm.mid"
python3 -B phase4/edit_midi.py "$TMPDIR/Rhythm.mid" --note 10 --velocity 72 --out "$TMPDIR/Edited.mid"
python3 -B phase4/render_midi.py "$TMPDIR/Edited.mid" "$TMPDIR/Edited.wav"
python3 -B phase4/test_edit.py
```

## 第一轮实验

第 18–25 小节的音频和乐谱在本机媒体盘的 Takes/Phase4-01/Summer。录音参考只听了公开播放的片段。用户已在对话中发送了带吉他行的截图，因此不能视为盲测。A 的生成程序只读 brief.json，使用 Dmaj7 与 Gmaj7 作和声假设。先写入 A/18-25/locked.sha256，再独立建立 B/18-25。B 按首张截图手工辨读，短音长度、部分切分和动态为估计。鼓与贝斯也有简化。此实验不包含人声。

| 内容 | 第一轮结果 |
|---|---|
| Shared/SummerAB.logicx | 118 BPM。1–8 小节 A，9–16 小节 B。Simple Foundation 和 SoCal 两条 MIDI，另有两条已处理的立体声吉他音频。音频已复制进包 |
| Summer-Logic-AB.wav | Logic 导出 48 kHz / 24 bit，32.542 秒。A 与 B 均约 −20.6 LUFS。约 16.27 秒切换 |
| 主音 | A 和 B 各 63 音，起音相近 38 对，音高也相同 2 对。平均 MIDI 音高分别为 71.2 和 65.5 |
| 节奏 | A 有 152 个弦音，B 有 192 个。起音相近 96 对，音高也相同 52 对。一次和弦扫弦可产生多个弦音 |

两把吉他分开经过 Brit and Clean。效果模板中的点击声用静音尾段的同步信号相减去除，118 BPM 工程的节拍器已关闭并重新并轨。交付只用最终并轨与独立的吉他分轨。早期测试文件含节拍器。下次打开新模板先关节拍器。

describe.py 是第一版受限词汇生成器。它响应“留白、反拍、加密、高音、九度、连奏”等指令，尚未理解完整自然语言。A 的第一轮结果显示密度吻合并不足以还原旋律。不要调换本轮数据。

## 实时处理器与验证

VGProcessor 在音频线程之外构造。每个实例接收一把吉他的原始 MIDI 消息，按块内采样偏移输出单声道浮点拾音器信号。通道 1–6 从低 E 到高 E。消息顺序遵循 [VG-MIDI](../phase1/MIDI.md)。音频线程不负责磁盘读写、构造模型或解析 SMF。GRM 源码只增加一个友元声明，显式传递每根弦的动作。开关音和 CC 均支持，压力中间值以预分配的模态阻尼和频率比插值近似，滑音沿用 GRM 的实时路径。与离线演奏编译器声音存在差异。时间戳非法时静音并复位。停播和定位由宿主调用 reset，AU 会在停止或播放位置跳变后复位。从持续音中间开始播放时需要宿主补发音符。

从仓库根目录执行，先把 TAKES 设为 SSD 的媒体目录。测试需新路径，默认共测六组原始谱及其开关音版本。压力模式增加每组采样率和缓冲区下的 38 遍 Rock，合计约 608 秒模拟音频。每遍从复位开始。报告统计每次 process 的耗时和超过块时限的次数，不含实际设备和宿主调度。测试拦截普通 C++ new/delete，无法覆盖所有系统分配。

```bash
export TMPDIR="$TAKES"
python3 -B phase4/check.py "$TAKES/LiveCheck" --stress
python3 -B phase4/describe.py "$TAKES/Phase4-01/Summer/brief.json" "$TAKES/NewPair"
python3 -B phase4/compare.py "$TAKES/Phase4-01/Summer" 18-25
```

本机 Test02 在 44.1/48 kHz × 128/256 帧四组均通过。相同配置下 CC 与开关音输出逐样本一致。Rock 长测平均处理耗时为块时限的 2.78%–3.03%，该轮未观察到超时。初测曾有一次超时。不同缓冲长度的 GRM 信号存在细微差异，不能保证跨配置逐样本相同。compare.py 逐音按时间一对一配对，容差为 1/8 拍。音高匹配要求绝对音高一致，未评估风格喜好。
