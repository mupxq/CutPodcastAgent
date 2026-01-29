# CutPodcastAgent

基于 Whisper 的智能播客语音识别与剪辑工具

## 功能特性

- **语音识别** - 使用 OpenAI Whisper 模型将音频转换为文字，支持多语言识别
- **智能分析** - 使用大语言模型（LLM）分析语音内容，根据提示词提取特定片段
- **音频剪辑** - 根据分析结果剪辑音频片段并合并输出，支持交叉淡入淡出效果
- **Web界面** - 提供 Flask Web 用户界面，支持文件上传和任务管理
- **桌面GUI** - 提供 Tkinter 桌面应用程序

## 项目结构

```
CutPodcastAgent/
├── main.py              # 主入口文件
├── requirements.txt     # 项目依赖
├── config/
│   └── config.yaml      # 配置文件
├── src/                 # 源代码目录
│   ├── asr/             # 自动语音识别模块
│   │   └── whisper.py   # Whisper语音识别实现
│   ├── llm/             # 大语言模型模块
│   │   └── client.py    # LLM客户端实现
│   ├── analysis/        # 内容分析模块
│   │   └── analyzer.py  # 内容分析器
│   ├── audio/           # 音频处理模块
│   │   └── clipper.py   # 音频剪辑器
│   └── utils/           # 工具模块
│       ├── config.py    # 配置管理
│       └── json_handler.py # JSON文件处理
├── web/                 # Web界面
│   ├── app.py          # Flask应用
│   ├── static/         # 静态资源
│   └── templates/      # HTML模板
├── gui/                # 桌面GUI
│   └── transcribe_window.py # Tkinter界面
├── output/             # 输出目录
├── uploads/           # 上传文件目录
└── logs/              # 日志目录
```

## 安装

### 环境要求

- Python 3.8+
- FFmpeg

### 安装 FFmpeg

**macOS:**
```bash
brew install ffmpeg
```

**Linux:**
```bash
sudo apt-get install ffmpeg
```

**Windows:**
下载 FFmpeg 并添加到系统 PATH

### 安装依赖

```bash
pip install -r requirements.txt
```

## 配置

编辑 `config/config.yaml` 文件配置模型和参数：

```yaml
models:
  - provider: "zhipu"
    api_key: "your_api_key"
    base_url: "https://open.bigmodel.cn/api/paas/v4/"
    model: "glm-4-flash"

whisper:
  model_size: base    # tiny/base/small/medium/large
  language: zh        # zh/en/ja等

audio:
  crossfade: 0.5      # 交叉淡入淡出时间(秒)
  format: mp3
  bitrate: 128k
```

## 使用方法

### Web 界面

启动 Web 服务：

```bash
python main.py
```

访问 http://localhost:5010

### 桌面 GUI

```bash
python gui/transcribe_window.py
```

### API 调用

```python
from src.asr.whisper import WhisperASR
from src.analysis.analyzer import ContentAnalyzer
from src.audio.clipper import AudioClipper

# 语音识别
asr = WhisperASR(model_size="base", language="zh")
segments = asr.transcribe("audio.mp3")

# 内容分析
analyzer = ContentAnalyzer()
result = analyzer.analyze(segments, prompt="找出有趣的片段")

# 音频剪辑
clipper = AudioClipper()
clipper.clip_and_merge(
    audio_file="audio.mp3",
    segments=result.selected_segments,
    output_file="output.mp3"
)
```

## 工作流程

1. 上传音频文件（支持 mp3, wav, m4a, mp4, flac, ogg 等格式）
2. 选择 Whisper 模型进行语音识别
3. 生成带时间戳的文本片段，保存到 JSON 文件
4. 使用 LLM 根据提示词分析内容
5. 选择符合条件的片段进行剪辑
6. 输出剪辑后的音频文件

## 支持的 LLM 提供商

- 智谱 AI (GLM-4)
- DeepSeek
- OpenAI (GPT-4/GPT-3.5)
- 硅基流动
- 其他 OpenAI 兼容的 API

## 许可证

MIT License
