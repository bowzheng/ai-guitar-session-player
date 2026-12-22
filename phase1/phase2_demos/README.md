# Phase 2 演奏试听

在仓库根目录完成引擎构建后，给脚本传入一个尚未使用的 SSD 子目录。脚本使用 Python 3.9+ 和项目内的 phase1/engine。不要启用 Python 的 -O 选项，以免禁用测试断言。

```bash
export TMPDIR="/Volumes/Extreme SSD/Documents/projects/virtual guitar/Media/Takes"
python3 -B phase1/phase2_demos/render.py "$TMPDIR/Phase2-Repeat01"
```

每段 8 小节，另留 1 小节衰减。每把吉他一个 MIDI 文件，每条 MIDI 内六个弦通道。脚本生成原谱、逐弦事件、干声、CC 与键位切换两种 MIDI，核对双声道排列、每小节发声及两种解码结果，并离线回放每首的左轨 MIDI。回放长度按 MIDI 中整数微秒拍长计算。脚本不调用 Logic。

| 名称 | BPM | Logic 试听设置 | 建议听的位置 |
|---|---:|---|---|
| Funk | 100 | Left，Brit and Clean | 比较第 1 和第 5 小节变奏，检查死音和切音的区分 |
| Rock | 135 | Left 和 Right 各一条 US Metal，声像 −64 和 +63 | 第 4 小节逐步松掌，第 5 小节开放扫弦，另听单声道 |
| Blues | 100 | Left，Warm British Combo | 第 5 小节预推回落，第 7 小节双音只有 B 弦改变音高 |
| Hard | 132 | Left，US Metal | 第 2、5 小节捏弦泛音，第 4 小节点弦，第 8 小节收尾 |

从第 1 小节同一起点导入，关闭输入监听。Logic 导出区间为第 1 至第 10 小节起点，48 kHz、24 位、立体声 WAV，关闭归一化。人工试听后再决定是否合入 main。
