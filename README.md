# Virtual Guitar

从和弦和节奏生成物理建模电吉他。每次生成两条独立 DI、合并试听、逐弦 MIDI 和可复现的演奏事件。Logic Pro 负责效果和并轨。离线引擎无需启动 Logic。

## 在另一台 Mac 安装

将源码解压到任意可写目录，或用已授权的 GitHub 账号克隆此私有仓库。不要把同一份已编译程序在两种 CPU 之间复制。在项目根目录执行下列命令。

```bash
bash install.sh
```

需要 Python 3.9+ 及支持 C++20 的 Xcode Command Line Tools。缺编译器时运行 xcode-select --install。安装时会在本机重新编译，跑三种演奏样例和固定种子复现测试，通过后安装到当前 CODEX_HOME 的 skills/virtual-guitar（默认 ~/.codex/skills/virtual-guitar）。可重复执行。运行时使用标准库，无需联网或挂载原 SSD。新开 Codex 对话即可尝试：

> $virtual-guitar 用 Em9 和 A13 做两小节 100 BPM funk，保留 MIDI 和 DI。

从任意目录也可以直接运行：

```bash
VG="${CODEX_HOME:-$HOME/.codex}/skills/virtual-guitar"
python3 "$VG/scripts/play.py" "Take01" C G Am F --bpm 135 --style rock
python3 "$VG/scripts/play.py" "Take02" Em9 A13 --bpm 100 --style funk
python3 "$VG/scripts/player.py" "$VG/scripts/lead.json" "Take03"
```

每次使用新输出目录。play.py 拒绝覆盖。player.py 是底层接口，会重写同名文件。格式详见 [演奏说明](phase1/README.md)。4/4、标准调弦、每小节 16 格。编辑 phase1/preferences.json 管理默认速度、种子、扫弦和切音时长。Logic 音色和声像给 Skill 读取，优先采用用户指令。Funk 用 Brit and Clean，Rock 节奏用 US Metal，Blues 主音用 Warm British Combo。

## 同步和验收

- Git 克隆运行 bash update.sh，仅在干净的 main 分支快进拉取，再构建、测试和更新 Skill。源码 ZIP 请解压到新目录重新安装。修改配置后在源仓库提交并推送，再在其他电脑更新。没有定时后台同步。
- 每台 Mac 运行 bash test.sh（先完成安装）。测试会生成三套临时样例，检查 120 组和弦、MIDI 配对与推弦复位、双轨交织、非静音、时长及同机可重复性。记录平台与音频摘要，跨 CPU 的浮点差异可能导致摘要不同。
- Logic 验收用 C G Am F 的 135 BPM rock。两条单声道文件从第 1 小节同时导入，第 5 小节进入开放和弦，第 10 小节结束。加 US Metal，各自左右声像，确认 16 秒、48 kHz、24 bit，听两轨和单声道合并。Logic 音色需本机音色库。该步骤须在界面操作，脚本不会控制 Logic。
- 在 iCloud 中保存包含音频的 Logic 工程，旁边建同名 Takes 文件夹存源谱、MIDI 和干声。等同步完成再从另一台打开。不要同时编辑同一工程。仓库不存歌曲素材。
- phase0 为早期对照测试，选用时额外需要 NumPy，运行 bash phase0/check.sh 会重新生成七组干声、内置音箱和房间处理文件。日常用 phase1 即可。

## 来源和许可

项目按 AGPL-3.0-or-later 提供。已附构建所需的上游头文件和许可证，保留原作者标注。

- [GRM Guitar](https://github.com/innermost47/grm-guitar-vst/tree/63ea7aca608fb39ff428171a35c2d0a17b5d99d1)
- [cppgrm](https://github.com/innermost47/cppgrm/tree/385ae0d51170c29705c078cb91f15f8aae4e6093)

## MIDI 协议 v1.0

参阅 [协议、单轨奏法表与回放命令](phase1/MIDI.md) 和 [机器可读映射](phase1/protocol.json)。安装后可用 vg_midi.py 从 MIDI 直接重建一把吉他的 DI。示例 demo.json 支持默认 CC 与 --keyswitch 两种导出。

## Phase 2 · 首批奏法预览

[六小节演奏谱](phase1/expression.json) 使用分级掌根制音、三种推弦轨迹及指定分音。只使用 GRM 原有演奏模型。详见 [谱面字段](phase1/README.md) 与 [MIDI 扩展](phase1/MIDI.md)。在本分支运行 bash install.sh，回到 main 后重新安装即可切换稳定版。update.sh 只更新 main 分支。

## Phase 3 · 演奏风格与智能指法

新安装后，按需给 play.py 加上 --feel funk、rock、blues 或 hard。--style 选择节奏模板，--feel 决定演奏。已有 JSON 谱面保持原行为。新建 --style funk 默认采用试听版 C，rock、verse 和 chorus 默认使用 Rock B 的重音和闷音处理。用 --feel legacy 恢复旧版演奏。新写 Blues 主音谱时，技能默认使用 Blues B 的力度和时序。[演奏说明](phase1/README.md) 包含自动扫弦、断奏、位置偏好和 Hard Rock B 版回放方法。

```bash
VG="${CODEX_HOME:-$HOME/.codex}/skills/virtual-guitar"
python3 "$VG/scripts/play.py" "$TAKES/Funk03" Em9 A13 Dmaj7 B7 --bpm 100 --style funk --seed 310
python3 "$VG/scripts/player.py" "$VG/scripts/rock_b.json" "$TAKES/RockB"
python3 "$VG/scripts/player.py" "$VG/scripts/blues_b.json" "$TAKES/BluesB"
```

运行前将 TAKES 设为你的媒体目录。用相同的 --seed 和 --voicing 对比 --humanize 0 和 1，可以单听演奏变化。

通过 `python3 -B phase1/phase3_demo.py "$TAKES/Phase3-Funk"` 生成同一节奏的四段干声，需要新的输出目录。Compare_DI.wav 每 12 秒切换一版。A 保留原版，B 仅换紧凑指法，C 加入 Funk 演奏，D 将偏好把位移到第 12 品。用 100 BPM 和同一条 Brit and Clean 音轨试听。试听脚本不会启动 Logic。

运行 `python3 -B phase1/phase3_pairs.py "$TAKES/Phase3-Pairs"` 可在新目录生成 Rock 和 Blues 的 A/B 干声、MIDI 和谱面。A 使用 Phase 2 原谱，B 仅增加对应的 feel。脚本会核对两版的音数、弦、品位、演奏技法和制音深度。Rock 用 135 BPM、US Metal 双轨，左右分别置于 −64 和 +63。Blues 用 100 BPM、Warm British Combo，仅使用 Left。每版 8 小节加 1 小节尾音。试听时将 Logic 导出后的各段分别用固定增益调至 −22 LUFS。

## Phase 4 · 实时演奏与四段验证

[Virtual Guitar AU、可选制音与 MIDI 编辑](phase4/README.md)。以 Chinese Football《夏日限定女朋友》的前奏、16 小节主歌、16 小节副歌和完整间奏独奏检验工作流。共 65 小节。音频、分轨谱和 Logic 工程只保存在媒体盘。

## Phase 5 · 键盘演奏与 Logic 音色库

[安装、普通 MIDI 自动分弦、面板、音色及验证](phase5/README.md)。在 Logic 的乐器插槽选择 AU Instruments → Bow Zheng → Virtual Guitar → Mono。也可用配套的 Logic 用户音色加载整条效果链。
