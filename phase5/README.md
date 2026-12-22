# Virtual Guitar 0.5.1 · 在 Logic 里弹吉他

打开配套的 Virtual Guitar Keys.logicx。四轨分别在第 1、5、9、13 小节起奏。每段四小节，112 BPM，4/4。全部使用普通通道 1 的 MIDI 音符和力度。选一轨，按 P 改音高、长度和力度，也可把四段复制到同一轨换用同一种音色。每把吉他只用一轨。

## 新建吉他轨

- 在 Logic 的资源库里选 **User Patches → Virtual Guitar**，右键音色，选 **New Track with Patch**。已有乐器轨可用 **Replace Patch**，会替换该轨音源及效果链，保留 MIDI。若列表为空，检查是否装了配套的四个 .patch。
- 自选效果链时，新建 Software Instrument，在 Instrument 插槽点列表箭头，选 **AU Instruments → Bow Zheng → Virtual Guitar → Mono**。把效果器接在 Audio FX。原轨道的 Studio Grand 名称和钢琴图标可能保留，实际音源看 Instrument 插槽。单击插槽中央打开插件，在 View 选 Editor。
- 单独安装 AU 即可弹奏。面板顶部四个按钮改变吉他参数，整条 Logic 音色还附带下表的效果。切换按钮会重置其他面板参数，切换后再设定输入、制音等。

| 音色 | 拾音器 | Tone | 输出 | Palm mute | Logic 效果链来源 |
| --- | --- | --- | --- | --- | --- |
| Clean | Neck | 8.6 | 1 | 0 | Brit and Clean |
| Funk | Classic | 10 | 1 | 0 | Brit and Clean |
| British | Bridge | 7.8 | 0.82 | 0 | British Invasion |
| Hard Rock | Bridge | 9.6 | 0.76 | 68% | US Metal |

## 一轨多奏法

**普通键盘**用 Auto 或 Keyboard。标准调弦，0–19 品，音高 40–83，最多六根弦。指板显示按下的音。和弦自动分弦，超出指板或弦数的音可能被省略。分弦不会自动添加扫弦时差，扫弦请错开各音起点。CC64 延音，CC1 给下一音加揉弦，弯音轮向上最多两个半音，向下回到原音。

**逐弦 MIDI** 用 VG-MIDI，轨道 MIDI Out Channel 设 All，保留通道 1–6 和所有控制器。Auto 看到这些通道上的 CC20–23 或键位 24–32 后会按逐弦模式处理，直到复位或切换模式。误触低键后可直接切到 Keyboard。保留 Phase 4 干声时选 Funk 的默认琴体设置，输出恢复到原工程的值，保留原效果器。详见 [逐弦 MIDI](../phase1/MIDI.md)。

- **Release** 默认 As played。要让部分和弦快速收住，在那几次起音前把 Fast release 自动化切到 Choke，后续起音前恢复 As played。按实际停音点缩短音符。也可逐音写入 [制音标记](../phase4/README.md)。不要给整轨强制制音。
- **Palm mute** 控制拨弦时的手掌阻尼，0 沿用逐弦数据。Hard Rock 的开放段可拉回 0。**Dead** 是左手哑音。三种动作可分别编辑。
- **Articulation** 选 Legato 或 Slide，弹单音并让相邻音稍微重叠，便于在同一弦上击弦、勾弦或滑音。另有 Tap、Harmonic、Pinch。As played 恢复逐弦指令。普通 MIDI 无法推断全部演奏意图，指定弦位与细节请用逐弦模式。
- 按 A 展开轨道自动化，在 Virtual Guitar 下选参数。插件每个音频块读取一次参数。精确到单音的奏法优先用 MIDI 控制器。

## 在另一台 Mac 安装

macOS 14+，Xcode Command Line Tools（支持 C++23 的 clang），Python 3.9+。先保存并退出 Logic。将源码包解压到 SSD，按 RESTORE.md 在本机编译安装。保持相同的插件标识 aumu / Vg04 / BwZg，兼容已有工程。macOS 用户插件目录和音色库仅存放运行所需文件，工程及音频放在 SSD。

在源码根目录运行，BUILD 是 SSD 上专用构建目录的绝对路径，PACK 是解压后的配套包目录。离线构建先将源码包里的 AudioUnitSDK.tar.gz 放到 BUILD。普通技能安装 bash install.sh 和 AU 安装分开执行。

```bash
bash phase4/au/build.sh "$BUILD" --install
bash phase5/install-presets.sh "$PACK/Presets"
bash phase5/install-patches.sh "$PACK/Patches"
bash phase5/test.sh "$BUILD" --host
```

两个音色安装脚本保留已存在的同名内容。重新打开 Logic，首次使用需完成音频单元扫描。如果音色库未刷新，先检查插槽中的 Bow Zheng 和插件管理器。工程支持 44.1 或 48 kHz，建议使用 Mono。Stereo 输出左右为相同干声。另一台实体 Mac 和物理键盘仍待实测。

## 回归测试

test.sh 在新目录下运行分弦和实时内存分配检查，生成四段普通 MIDI、四个 AU 预设和分段匹配电平的 Keyboard-DI.wav。加 --host 还运行 Apple auval、实际注册组件的状态读写、和弦播放、指板状态和界面加载测试。Logic 工程与整条音色通过 Logic 单独保存，脚本不控制 Logic。
