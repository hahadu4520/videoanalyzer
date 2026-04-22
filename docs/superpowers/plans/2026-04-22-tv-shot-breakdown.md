# TV Shot Breakdown Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a standalone open-source CLI tool for TV shot breakdown analysis that works interactively in Claude Code, automatically preparing shots/dialogue/frames and generating a beautiful HTML report after interactive analysis.

**Architecture:** The tool follows a modular pipeline architecture: each step (video probe → audio extract → transcribe → detect shots → extract frames → align dialogue → interactive analysis → slice → generate HTML) is implemented in its own module with clear data class interfaces. This keeps each module focused and testable.

**Tech Stack:** Python 3.8+, ffmpeg-python, OpenAI Whisper, scenedetect, Jinja2, dataclasses, JSON for project storage, Chart.js for HTML statistics.

---

### Task 1: Create config.py

**Files:**
- Create: `src/config.py`

- [ ] **Step 1: Write the dataclass for Config**

```python
from dataclasses import dataclass
import yaml
import os
from typing import Optional

@dataclass
class WhisperConfig:
    model_name: str = "base"
    model_dir: Optional[str] = None

@dataclass
class FrameExtractionConfig:
    extract_middle_frame: bool = True
    quality: int = 95

@dataclass
class SlicingConfig:
    codec: str = "libx264"
    crf: int = 23

@dataclass
class Config:
    output_root: str = "./output"
    whisper: WhisperConfig = None
    frame_extraction: FrameExtractionConfig = None
    slicing: SlicingConfig = None

    def __post_init__(self):
        if self.whisper is None:
            self.whisper = WhisperConfig()
        if self.frame_extraction is None:
            self.frame_extraction = FrameExtractionConfig()
        if self.slicing is None:
            self.slicing = SlicingConfig()
```

- [ ] **Step 2: Write load_config function**

```python
def load_config(config_path: str = "config/default.yaml") -> Config:
    """Load config from YAML file."""
    default_path = os.path.join(os.path.dirname(__file__), "..", "config", "default.yaml")
    path = config_path if os.path.exists(config_path) else default_path
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return Config(**data)
```

- [ ] **Step 3: Create default.yaml**

```yaml
output_root: ./output
whisper:
  model_name: base
  model_dir: ~/.cache/whisper
frame_extraction:
  extract_middle_frame: true
  quality: 95
slicing:
  codec: libx264
  crf: 23
```

- [ ] **Step 4: Commit**

```bash
mkdir -p config
git add src/config.py config/default.yaml
git commit -m "feat: add config module with default settings"
```

### Task 2: Verify datatypes.py matches spec

**Files:**
- Check: `src/datatypes.py` (already exists from our work)

Already implemented correctly with all required dataclasses:
- `VideoInfo`
- `DialogueLine`
- `ShotAnalysis`
- `Shot` (with `duration` property)
- `Statistics`
- `ProjectData`

No changes needed.

### Task 3: Create or verify utils.py

**Files:**
- Modify: `src/utils.py` (needs adding missing functions for standalone)

- [ ] **Step 1: Add ensure_dir function**

```python
import os
import re
from typing import Any
import json
from dataclasses import asdict

from src.datatypes import ProjectData

def ensure_dir(path: str) -> None:
    """Create directory if it doesn't exist."""
    os.m.makedirs(path, exist_ok=True)
```

- [ ] **Step 2: Add get_safe_filename function**

```python
def get_safe_filename(filename: str) -> str:
    """Convert title to safe filename."""
    return re.sub(r'[^\w\-_.]', '_', filename)
```

- [ ] **Step 3: Add save_project_data function**

```python
def save_project_data(project_dir: str, project_data: ProjectData) -> None:
    """Save project data to JSON."""
    data_path = os.path.join(project_dir, "data.json")
    with open(data_path, "w", encoding="utf-8") as f:
        json.dump(asdict(project_data), f, indent=2, ensure_ascii=False)
```

- [ ] **Step 4: Add export_shots_csv function**

```python
import csv

def export_shots_csv(project_dir: str, shots: list[Any]) -> None:
    """Export shot list to CSV for spreadsheet analysis."""
    csv_path = os.path.join(project_dir, "shots.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["shot_id", "start_time", "end_time", "duration", "num_dialogue_lines"])
        for shot in shots:
            writer.writerow([
                shot.shot_id,
                f"{shot.start_time:.3f}",
                f"{shot.end_time:.3f}",
                f"{shot.duration:.3f}",
                len(shot.dialogue)
            ])
```

- [ ] **Step 5: Commit**

```bash
git add src/utils.py
git commit -m "feat: add utility functions ensure_dir, save_project_data, export_shots_csv"
```

### Task 4: Implement video_info.py

**Files:**
- Create: `src/video_info.py`

- [ ] **Step 1: Write probe_video function using ffmpeg**

```python
import json
import subprocess
from typing import Optional

from src.datatypes import VideoInfo
from src.config import Config

def probe_video(video_path: str, config: Config) -> VideoInfo:
    """Probe video file and get duration/width/height/fps."""
    cmd = [
        "ffprobe",
        "-v", "error",
        "-print_format", "json",
        "-show_entries", "stream=width,height,r_frame_rate,duration",
        "-select_streams", "v:0",
        video_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    stream = data["streams"][0]

    width = int(stream["width"])
    height = int(stream["height"])

    # r_frame_rate is "num/den"
    num, den = stream["r_frame_rate"].split("/")
    fps = float(num) / float(den)

    duration = float(stream["duration"])

    # Get filename as title
    title = os.path.splitext(os.path.basename(video_path))[0]

    return VideoInfo(
        path=video_path,
        title=title,
        duration=duration,
        width=width,
        height=height,
        fps=fps
    )
```

- [ ] **Step 2: Commit**

```bash
git add src/video_info.py
git commit -m "feat: add video_info.py with ffprobe probing"
```

### Task 5: Implement scene_detector.py (already started, verify complete)

**Files:**
- Modify: `src/scene_detector.py` (add `detect_shots_by_dialogue_gap`)

Already has:
- `Correction` base class
- `MergeCorrection`
- `SplitCorrection`
- `apply_corrections`
- `detect_shots_by_dialogue_gap` ✅ (already implemented in our work)
- `merge_shots_by_dialogue` ✅

Confirm:

```python
from typing import List
from src.datatypes import Shot, DialogueLine

def detect_shots_by_dialogue_gap(dialogue: List[DialogueLine], gap_threshold: float = 2.0) -> List[Shot]:
    """Detect scenes purely by dialogue gaps - NO content detection from video."""
    if not dialogue:
        return []
    sorted_dialogue = sorted(dialogue, key=lambda d: d.start_time)
    shots = []
    current_id = 1
    current_start = sorted_dialogue[0].start_time
    current_end = sorted_dialogue[0].end_time

    for i in range(1, len(sorted_dialogue)):
        prev = sorted_dialogue[i-1]
        curr = sorted_dialogue[i]
        gap = curr.start_time - prev.end_time
        if gap > gap_threshold:
            shots.append(Shot(shot_id=current_id, start_time=current_start, end_time=current_end))
            current_id += 1
            current_start = curr.start_time
        current_end = curr.end_time
    shots.append(Shot(shot_id=current_id, start_time=current_start, end_time=current_end))
    return shots
```

This is already correct. Check if video content detection exists:

- [ ] **Step 1: Verify/implement detect_scenes with scenedetect**

```python
from scenedetect import detect, ContentDetector

def detect_scenes(video_info: VideoInfo, config: Config) -> List[Shot]:
    """Detect scenes using video content detection (scenedetect)."""
    detector = ContentDetector()
    scene_list = detect.detect(video_info.path, detector)
    shots = []
    for i, (start, end) in enumerate(scene_list, 1):
        shots.append(Shot(
            shot_id=i,
            start_time=start.get_seconds(),
            end_time=end.get_seconds()
        ))
    return shots
```

- [ ] **Step 2: Implement merge_shots_by_dialogue** (already exists, verify)

```python
def merge_shots_by_dialogue(shots: List[Shot], dialogue: List[DialogueLine], min_segment_duration: float = 5.0) -> List[Shot]:
    """Merge detected video scenes by dialogue paragraphs. Keep shots at least min_segment_duration."""
    if not shots:
        return []
    # Align all dialogue to shots first
    for shot in shots:
        shot.dialogue.clear()
    for line in dialogue:
        mid = (line.start_time + line.end_time) / 2
        for shot in shots:
            if shot.start_time <= mid <= shot.end_time:
                shot.dialogue.append(line)
                break
    # Merge consecutive short shots
    merged = []
    current = None
    for shot in shots:
        if current is None:
            current = Shot(
                shot_id=len(merged) + 1,
                start_time=shot.start_time,
                end_time=shot.end_time,
                dialogue=shot.dialogue.copy()
            )
        else:
            current_duration = current.end_time - current.start_time
            if current_duration < min_segment_duration:
                # Merge
                current.end_time = shot.end_time
                current.dialogue.extend(shot.dialogue)
            else:
                merged.append(current)
                current = Shot(
                    shot_id=len(merged) + 1,
                    start_time=shot.start_time,
                    end_time=shot.end_time,
                    dialogue=shot.dialogue.copy()
                )
    if current is not None:
        merged.append(current)
    return merged
```

- [ ] **Step 3: Commit**

```bash
git add src/scene_detector.py
git commit -m "feat: complete scene_detector with both dialogue and video detection modes"
```

### Task 6: Implement frame_extractor.py

**Files:**
- Create: `src/frame_extractor.py`

- [ ] **Step 1: Write extract_frames function**

```python
import os
import ffmpeg

from src.datatypes import VideoInfo, Shot
from src.config import Config

def extract_frames(video_info: VideoInfo, shots: list[Shot], output_dir: str, config: Config) -> None:
    """Extract one key frame from each shot and save as JPEG."""
    os.makedirs(output_dir, exist_ok=True)

    for shot in shots:
        # Extract middle frame
        mid_time = (shot.start_time + shot.end_time) / 2
        output_path = os.path.join(output_dir, f"shot_{shot.shot_id:04d}.jpg")

        # Use ffmpeg to extract single frame
        (
            ffmpeg
            .input(video_info.path, ss=mid_time)
            .output(output_path, vframes=1, q=config.frame_extraction.quality)
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True)
        )

        shot.frame_path = f"frames/shot_{shot.shot_id:04d}.jpg"
```

- [ ] **Step 2: Commit**

```bash
git add src/frame_extractor.py
git commit -m "feat: add frame_extractor.py extracts middle frame for each shot"
```

### Task 7: Implement audio_extractor.py

**Files:**
- Create: `src/audio_extractor.py`

- [ ] **Step 1: Write extract_audio function**

```python
import ffmpeg

from src.datatypes import VideoInfo

def extract_audio(video_info: VideoInfo, output_path: str, config: Config) -> None:
    """Extract audio track to WAV for Whisper."""
    (
        ffmpeg
        .input(video_info.path)
        .output(output_path, acodec='pcm_s16le', ac=1, ar='16k')
        .overwrite_output()
        .run(capture_stdout=True, capture_stderr=True)
    )
```

- [ ] **Step 2: Write transcribe_audio function**

```python
import whisper
from typing import List

from src.datatypes import DialogueLine
from src.config import Config

def transcribe_audio(audio_path: str, config: Config, language: str = "zh") -> List[DialogueLine]:
    """Transcribe audio using Whisper, return segmented dialogue with timestamps."""
    model = whisper.load_model(config.whisper.model_name)
    result = model.transcribe(audio_path, language=language)
    dialogue = []
    for segment in result["segments"]:
        dialogue.append(DialogueLine(
            start_time=segment["start"],
            end_time=segment["end"],
            text=segment["text"].strip()
        ))
    return dialogue
```

- [ ] **Step 3: Commit**

```bash
git add src/audio_extractor.py
git commit -m "feat: add audio_extractor.py extract audio and transcribe with Whisper"
```

### Task 8: Implement text_aligner.py

**Files:**
- Create: `src/text_aligner.py`

- [ ] **Step 1: Write align_dialogue_to_shots function**

```python
from typing import List

from src.datatypes import DialogueLine, Shot

def align_dialogue_to_shots(dialogue: List[DialogueLine], shots: List[Shot]) -> None:
    """Align dialogue lines to shots based on timestamp. Clears existing dialogue first."""
    # Clear existing
    for shot in shots:
        shot.dialogue.clear()

    # Assign each line to the shot that contains its midpoint
    for line in dialogue:
        mid = (line.start_time + line.end_time) / 2
        for shot in shots:
            if shot.start_time <= mid <= shot.end_time:
                shot.dialogue.append(line)
                break
```

- [ ] **Step 2: Commit**

```bash
git add src/text_aligner.py
git commit -m "feat: add text_aligner.py align dialogue to shots by timestamp"
```

### Task 9: Implement html_generator.py

**Files:**
- Create: `src/html_generator.py`

- [ ] **Step 1: Write calculate_statistics function**

```python
from typing import List, Optional

from src.datatypes import Shot, Statistics, VideoInfo

def calculate_statistics(shots: List[Shot], total_duration: float) -> Statistics:
    """Calculate statistics from analyzed shots."""
    shot_size_dist: dict[str, int] = {}
    movement_dist: dict[str, int] = {}

    for shot in shots:
        if shot.analysis:
            ss = shot.analysis.shot_size
            cm = shot.analysis.camera_movement
            shot_size_dist[ss] = shot_size_dist.get(ss, 0) + 1
            movement_dist[cm] = movement_dist.get(cm, 0) + 1

    total_shots = len(shots)
    avg_duration = total_duration / total_shots if total_shots > 0 else 0.0

    return Statistics(
        total_shots=total_shots,
        total_duration=total_duration,
        avg_shot_duration=avg_duration,
        shot_size_distribution=shot_size_dist,
        camera_movement_distribution=movement_dist
    )
```

- [ ] **Step 2: Write generate_preview_html function**

```python
import os
from jinja2 import Environment, FileSystemLoader

from src.datatypes import VideoInfo, ProjectData, Shot

def generate_preview_html(video_info: VideoInfo, shots: list[Shot], output_path: str) -> None:
    """Generate preview HTML before analysis."""
    env = Environment(loader=FileSystemLoader(os.path.join(os.path.dirname(__file__), "templates")))
    template = env.get_template("preview.html")
    # Just use the same template as final HTML for preview
    html = template.render(
        title=video_info.title,
        video=video_info,
        shots=shots,
        stats=None
    )
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
```

- [ ] **Step 3: Write generate_final_html function**

```python
def generate_final_html(project_data: ProjectData, output_path: str) -> None:
    """Generate final HTML report after analysis."""
    env = Environment(loader=FileSystemLoader(os.path.join(os.path.dirname(__file__), "templates")))
    template = env.get_template("index.html")
    html = template.render(
        title=project_data.video.title,
        video=project_data.video,
        shots=project_data.shots,
        stats=project_data.statistics
    )
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
```

- [ ] **Step 4: Copy index.html template to src/templates/**

Already created in our work. Verify:
- Uses Chart.js from CDN
- Has tab switching (analysis / statistics)
- Uses relative paths for frames/clips
- JavaScript injects content correctly

- [ ] **Step 5: Update template to use video instead of image**

In `index.html`, change the renderContent function from `img` to `video`:

```javascript
if (shot.video_path) {
    html += `<div class="current-shot-video"><video controls src="${shot.video_path}" autoplay muted></video></div>`;
} else if (shot.frame_path) {
    html += `<div class="current-shot-image"><img src="${shot.frame_path}" alt="Shot ${shot.id}"></div>`;
}
```

Add CSS:

```css
.current-shot-video {
    text-align: center;
    margin-bottom: 1.5rem;
}
.current-shot-video video {
    max-width: 100%;
    max-height: 70vh;
    border-radius: 8px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
}
```

- [ ] **Step 6: Commit**

```bash
mkdir -p src/templates
git add src/html_generator.py src/templates/index.html
git commit -m "feat: add html_generator with statistics and HTML generation, use embedded video"
```

### Task 10: Implement video_slicer.py

**Files:**
- Create: `src/video_slicer.py`

- [ ] **Step 1: Write slice_shots function**

```python
import os
import ffmpeg

from src.datatypes import VideoInfo, Shot
from src.config import Config

def slice_shots(video_info: VideoInfo, shots: list[Shot], output_dir: str, config: Config) -> None:
    """Slice original video into individual shot clips."""
    os.makedirs(output_dir, exist_ok=True)

    codec = config.slicing.codec
    crf = config.slicing.crf

    for shot in shots:
        output_path = os.path.join(output_dir, f"shot_{shot.shot_id:04d}.mp4")
        duration = shot.end_time - shot.start_time

        (
            ffmpeg
            .input(video_info.path, ss=shot.start_time, t=duration)
            .output(output_path, codec=codec, crf=crf)
            .overwrite_output()
            .run(capture_stdout=True, capture_stderr=True)
        )

        shot.video_path = f"clips/shot_{shot.shot_id:04d}.mp4"
```

- [ ] **Step 2: Commit**

```bash
git add src/video_slicer.py
git commit -m "feat: add video_slicer.py slice individual shot clips from original video"
```

### Task 11: Update main.py to match full CLI spec

**Files:**
- Modify: `main.py` (already exists, update to match spec)

- [ ] **Step 1: Verify all subcommands exist**

Existing structure already has:
- `start` ✓
- `correct` ✓
- `analyze` ✓ (already updated for interactive Claude session use)
- `generate` ✓

Confirm the analyze command:
```python
elif args.command == "analyze":
    # Run AI analysis - interactive mode in current Claude session
    project_slug = args.project_id
    project_dir = os.path.join(config.output_root, project_slug)

    project_data = load_project(project_dir)
    video_info = project_data.video

    # Check which shots need analysis
    to_analyze = [s for s in project_data.shots if args.force or s.analysis is None]
    print(f"\nNeed to analyze {len(to_analyze)} shots.")
    print("I'll analyze them one by one interactively in this session.\n")

    print("Ready to start interactive analysis...\n")
    print("After you finish analyzing all shots in chat, run:")
    print(f"  python main.py generate {project_slug}")
```

This already matches what we need.

- [ ] **Step 2: Add --dialogue-only / --video-content flags to start command**

```python
# In start command add argument:
start_cmd.add_argument("--dialogue-only", action="store_true", help="Detect scenes purely by dialogue gaps (recommended)")
start_cmd.add_argument("--video-content", action="store_true", help="Detect scenes using video content change detection")
```

- [ ] **Step 3: Update detection logic in start to use the flag**

```python
if args.dialogue_only:
    # Pure dialogue gap detection
    from src.scene_detector import detect_shots_by_dialogue_gap
    shots = detect_shots_by_dialogue_gap(dialogue, args.gap_threshold)
    print(f"Detected {len(shots)} shots purely by dialogue gaps (threshold > {args.gap_threshold}s)")
else:
    # Normal detection using video content
    print(f"Detecting scenes using video content detection...")
    shots = detect_scenes(video_info, config)
    print(f"Found {len(shots)} scenes")

    # Merge shots by dialogue if requested
    if args.by_dialogue:
        from src.scene_detector import merge_shots_by_dialogue
        original_count = len(shots)
        shots = merge_shots_by_dialogine(shots, dialogue, min_segment_duration=5.0)
        print(f"Merged from {original_count} to {len(shots)} shots by dialogue")
```

- [ ] **Step 4: Commit**

```bash
git add main.py
git commit -m "refactor: update main.py CLI to match spec with both detection modes"
```

### Task 12: Update requirements.txt

**Files:**
- Modify: `requirements.txt`

- [ ] **Step 1: Verify all dependencies are listed**

```
ffmpeg-python
scenedetect
openai-whisper
pydantic
pillow
requests
tqdm
pyyaml
jinja2
```

All present ✓

- [ ] **Step 2: Commit**

```bash
git add requirements.txt
git commit -m "docs: update requirements.txt with all dependencies"
```

### Task 13: Create README.md

**Files:**
- Create: `README.md`

- [ ] **Step 1: Write complete README with installation and usage**

```markdown
# 🎬 TV Shot Breakdown

> 电视剧拉片分析工具 - 在 Claude Code 中交互式完成全自动拉片，自动切分镜头 + 转录台词 + AI逐镜头分析 + 生成漂亮HTML报告

## Features

- 🎥 **全自动预处理** - 提取音频 → Whisper 自动转录带时间戳台词 → 按台词停顿自动切分镜头 → 提取关键帧
- 👁️ **Interactive Claude Code Analysis** - Claude Code 直接在当前会话逐个分析截图，你不需要调用外部API
- 📊 **Beautiful HTML Report** - 生成带统计图表的最终报告，每个镜头嵌入视频直接播放
- 🎚 **Two detection modes** - 纯台词停顿切分（推荐给电视剧对话场景）或 视频内容检测切分
- ✂️ **Manual correction** - 支持手动合并分割错误的镜头
- 📁 **JSON project storage** - 所有数据保存为JSON方便后续处理
- 📈 **Statistics** - 自动统计景别分布、运镜分布，生成饼图

## Installation

1. **Install system dependencies:**

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt install ffmpeg
```

2. **Install Python dependencies:**

```bash
git clone https://github.com/[YOUR-USERNAME]/tv-shot-breakdown.git
cd tv-shot-breakdown
pip install -r requirements.txt
```

3. **Whisper will download the model on first use.** Default model is `base` (~1GB), you can change in `config/default.yaml`.

## Usage

### Start a new project

```bash
python main.py start --dialogue-only /path/to/your/video.mp4 --title "My Video" --language en
```

Options:
- `--dialogue-only` - Recommended: split shots by dialogue pauses (best for TV drama/dialogue heavy content)
- `--gap-threshold 2.0` - Split when gap between dialogue lines > N seconds
- `--video-content` - Use video content detection instead of dialogue-based splitting
- `--language zh` - Whisper language code (default: Chinese)
- `--title "Title"` - Custom title for the project

This will:
1. Extract audio
2. Transcribe dialogue with timestamps
3. Split into shots
4. Extract a key frame for each shot
5. Align dialogue to shots
6. Generate preview HTML at `output/your-title/preview.html`

### Correct shot boundaries (optional)

After previewing, if some shots are split wrong:

```bash
# Merge multiple shots into one (e.g., merge 1 to 3)
python main.py correct your-project --merge 1:3

# Split a shot at specific timestamp (e.g., split at 45.5 seconds)
python main.py correct your-project --split 45.5
```

### Interactive analysis in Claude Code

```bash
python main.py analyze your-project
```

Then in Claude Code:
- Claude will list which shots need analysis
- Claude reads each key frame image + dialogue
- Claude fills in the 7 analysis fields: **景别 | 运镜 | 构图 | 画面内容 | 光影 | 转场 | 评析**
- Analysis is automatically saved to `data.json` after each shot

### Generate final report

After all shots are analyzed:

```bash
python main.py generate your-project
```

This will:
1. Slice the original video into individual shot clips
2. Calculate statistics (shot size distribution, camera movement distribution)
3. Generate final HTML report at `output/your-project/index.html`

Open the HTML in your browser to browse the complete analysis!

## Output Structure

```
output/your-project/
├── data.json          # All project data (shots, dialogue, analysis)
├── shots.csv          # Shot list CSV for spreadsheet analysis
├── preview.html       # Preview HTML before analysis
├── index.html         # Final analysis report
├── frames/            # Extracted key frames (JPG)
└── clips/             # Sliced individual shot clips (MP4)
```

## Analysis Fields

Each shot gets analyzed with 7 fields:

| Field | Description |
|-------|-------------|
| **景别** | 远景 / 全景 / 中全景 / 中景 / 近景 / 特写 / 大特写 / 空镜 |
| **运镜** | 固定 / 推 / 拉 / 摇 / 移 / 跟 / 升降 / 甩 / 其他 |
| **构图** | Description of composition (centered, symmetric, leading lines, etc.) |
| **画面内容** | Description of what's in the frame |
| **光影** | Description of lighting (hard/soft, direction, color temperature) |
| **转场** | Transition type (hard cut, dissolve, fade, etc.) |
| **评析** | Optional brief analysis note |

## Configuration

Edit `config/default.yaml` or create `config/local.yaml` to override:

```yaml
output_root: ./output
whisper:
  model_name: base    # change to small/large for different accuracy/speed
  model_dir: ~/.cache/whisper
frame_extraction:
  extract_middle_frame: true
  quality: 95
slicing:
  codec: libx264
  crf: 23
```

## License

MIT
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: add complete README with installation and usage instructions"
```

### Task 14: Create .gitignore

**Files:**
- Create: `.gitignore`

- [ ] **Step 1: Add standard Python+output ignores**

```
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
venv/
.venv/
*.egg-info/
.installed.cfg
output/
.DS_Store
```

- [ ] **Step 2: Commit**

```bash
git add .gitignore
git commit -m "chore: add .gitignore"
```

