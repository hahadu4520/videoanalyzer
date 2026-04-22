# 🎬 TV Shot Breakdown
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

全自动影视剧拉片分析工具 - 用 Claude Code 交互式分析每一个镜头。

> **特点**:
> - 🎥 **全自动预处理**: 提取音频 → Whisper 自动转录台词 → 镜头切分 → 提取关键帧
> - 🤖 **Claude Code 交互式分析**: 在当前会话中逐镜头分析，自动填写结构化数据
> - 📊 **可视化 HTML 报告**: 统计分析 + 嵌入视频直接播放，支持景别/运镜分布图表
> - 🔀 **两种切分模式**: 纯台词停顿切分（推荐对话剧）或视频内容检测切分
> - ✂️ **手动校正**: 支持合并/分割镜头，校正自动切分结果
> - 💾 **JSON 数据存储**: 所有分析结果结构化保存，便于后续处理

## 📋 功能概览

```
输入视频文件
    ↓
提取音频 → Whisper 转录台词（带时间戳）
    ↓
镜头切分（两种模式可选）
    ↓
提取关键帧 → 生成预览 HTML
    ↓
在 Claude Code 中交互式分析每一个镜头
    ↓
自动切片每个镜头 → 生成最终 HTML 报告
    ↓
打开 HTML 浏览分析结果，点击直接播放每个镜头！
```

## 🚀 安装

### 依赖

- Python 3.10+
- FFmpeg (需要安装在系统 PATH)
- [Claude Code CLI](https://docs.anthropic.com/claude-code/) (用于交互式分析)

### 步骤

```bash
# 克隆项目
git clone https://github.com/your-username/tv-shot-breakdown.git
cd tv-shot-breakdown

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

### FFmpeg 安装

**macOS:**
```bash
brew install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt install ffmpeg
```

**Windows:**
下载从 [ffmpeg.org](https://ffmpeg.org/download.html) 并添加到 PATH

## ⚙️ 配置

编辑 `config/default.yaml` 自定义配置：

```yaml
output_root: ./output          # 输出目录
whisper:
  model_name: base            # Whisper 模型: tiny/base/small/medium/large
  model_dir: ~/.cache/whisper  # 模型缓存目录
frame_extraction:
  extract_middle_frame: true  # 提取镜头中间帧作为关键帧
  quality: 95                  # JPEG 质量
slicing:
  codec: libx264              # 切片视频编码
  crf: 23                     # 切片视频质量 (0-51，越小越好)
```

## 🎯 使用方法

### 1. 开始新项目

**纯台词切分模式（推荐对话为主的影视剧）:**
```bash
python main.py start your_video.mp4 --dialogue-only --language en --gap-threshold 2.0
```
- `--dialogue-only`: 只根据台词停顿切分镜头，两句间隔大于 `gap-threshold` 秒则切分
- `--language`: 语言代码，`en` 英语，`zh` 中文
- `--gap-threshold`: 切分阈值（秒），越大切分越少，越大段

**视频内容检测模式:**
```bash
python main.py start your_video.mp4 --title "Episode Title" --language en
```

**混合模式（视频检测 + 按对话合并）:**
```bash
python main.py start your_video.mp4 --by-dialogue --language en
```

### 2. 手动校正切分结果

生成预览后，打开 `preview.html` 查看，发现切分不对可以校正：

```bash
# 合并多个镜头 (合并 12 到 13，即 12、13 变成一个镜头)
python main.py correct your-project-id --merge 12:13

# 分割镜头 (在 45.5 秒处分割)
python main.py correct your-project-id --split 45.5
```

校正后会重新生成预览，继续检查直到满意。

### 3. 开始交互式分析

```bash
python main.py analyze your-project-id
```

这会在当前 Claude Code 会话中：
1. 列出需要分析的镜头
2. 逐个显示关键帧给 Claude
3. Claude 自动分析：景别、运镜、构图、画面内容、光影、转场、评析
4. 分析结果自动保存到项目 JSON

> 💡 整个过程全自动，你只需要坐在那里看或者喝杯咖啡～如果分析结果不满意，可以后续编辑 `data.json` 手工修改。

### 4. 生成最终报告

所有镜头分析完成后，自动触发切片和报告生成：
```bash
python main.py generate your-project-id
```

输出：
- `output/<project>/clips/` - 每个镜头切片 MP4
- `output/<project>/index.html` - 最终分析报告

### 5. 查看结果

直接在浏览器打开 `output/<project>/index.html`:

- **镜头分析 Tab**: 侧边栏点击镜头，右侧显示嵌入视频 + 完整分析结果 + 台词
- **统计汇总 Tab**: 景别分布饼图、运镜分布饼图、总体统计信息

## 📊 分析维度

每个镜头分析包含以下维度：

| 维度 | 说明 | 示例 |
|------|------|------|
| **景别** | 取景范围 | 远景、全景、中景、近景、特写、大特写 |
| **运镜** | 相机运动 | 固定、推、拉、摇、移、跟、升降、变焦 |
| **构图** | 构图方式 | 三分法、对称、框架、引导线、中心点 |
| **画面内容** | 描述主体场景 | 三个主角坐在咖啡馆对话，背景是玻璃窗 |
| **光影** | 光线色调 | 暖色调，室内柔和侧光 |
| **转场** | 转场方式 | 切、淡入淡出、叠化、闪白、划像 |
| **评析** | 可选评论分析 | 这个长镜头保持了场景完整性... |

## 🗂️ 项目输出结构

```
output/
└── Your.Project.Name/
    ├── data.json           # 所有项目数据（镜头、台词、分析结果）
    ├── shots.csv          # CSV 导出
    ├── audio.wav          # 提取的音频
    ├── preview.html       # 预览 HTML（校正用）
    ├── index.html         # 最终报告
    ├── frames/            # 关键帧
    │   ├── 001.jpg
    │   └── ...
    └── clips/             # 切片视频（分析后生成）
        ├── 001.mp4
        └── ...
```

## 💡 使用提示

### 什么时候用哪种切分模式？

| 模式 | 适用场景 | 优点 |
|------|----------|------|
| `--dialogue-only` | 对话为主的影视剧（情景喜剧、剧情片） | 自然按对话段落切分，不会过碎 |
| 视频内容检测 | 动作片、宣传片、少对话影片 | 按画面内容切分准确 |
| `--by-dialogue` | 先检测再按对话合并 | 兼顾内容和对话段落 |

### 提示词给 Claude

在交互式分析中，Claude 会自动按照分析维度填写。如果需要调整分析风格，可以修改 `src/scene_analyzer.py` 中的 system prompt。

### 大模型选择

如果使用 Claude 3.5 Sonnet/Opus，分析质量会更好。Claude Code 会自动使用你配置的模型。

## 📝 示例

项目中已经包含一个完整示例：`output/Friends.S01E24/` 是《老友记》S01E24 的完整分析，包含:
- 42 个镜头
- 完整台词转录
- 全部镜头分析完成
- 可以直接打开 `index.html` 看效果

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📄 License

MIT License - see LICENSE file for details

## 🙏 致谢

- [OpenAI Whisper](https://github.com/openai/whisper) - 语音转录
- [PySceneDetect](https://github.com/Breakthrough/PySceneDetect) - 视频场景检测
- [Chart.js](https://www.chartjs.org/) - 统计图表

---

**Made with ❤️ for film students and TV lovers**
